package main

import (
	"bytes"
	"context"
	"net"
	"net/http"
	"net/http/httptrace"
	"sync/atomic"
	"time"
)

// net/http removes Content-Length when it sees chunked encoding, and
// collapses duplicate lengths. Check the original header block before that
// normalization, leaving decoding and validation of the payload to net/http.
type headerWatch struct {
	buf   []byte
	done  bool
	valid atomic.Bool
}

func (h *headerWatch) observe(b []byte) {
	if h.done {
		return
	}
	for _, v := range b {
		if len(h.buf) >= http.DefaultMaxHeaderBytes {
			h.buf = nil
			h.done = true
			return
		}
		h.buf = append(h.buf, v)
		if !bytes.HasSuffix(h.buf, []byte("\r\n\r\n")) {
			continue
		}
		lines := bytes.Split(h.buf[:len(h.buf)-4], []byte("\r\n"))
		h.buf = nil
		fields := bytes.Fields(lines[0])
		if len(fields) > 1 && len(fields[1]) == 3 && fields[1][0] == '1' {
			continue
		}
		h.done = true
		declarations := 0
		for _, line := range lines[1:] {
			name, _, ok := bytes.Cut(line, []byte(":"))
			if !ok || len(name) == 0 || name[0] == ' ' || name[0] == '\t' || bytes.ContainsAny(line, "\r\n") {
				return
			}
			if bytes.EqualFold(name, []byte("Content-Length")) || bytes.EqualFold(name, []byte("Transfer-Encoding")) {
				declarations++
			}
		}
		h.valid.Store(declarations == 1)
		return
	}
}

type watchedConn struct {
	net.Conn
	current atomic.Pointer[headerWatch]
}

func (c *watchedConn) Read(p []byte) (int, error) {
	n, err := c.Conn.Read(p)
	if w := c.current.Load(); w != nil {
		w.observe(p[:n])
	}
	return n, err
}

type checkedTransport struct{ base *http.Transport }

func upstreamTransport() checkedTransport {
	d := &net.Dialer{Timeout: 10 * time.Second}
	return checkedTransport{base: &http.Transport{
		DisableCompression: true, MaxIdleConnsPerHost: 8, IdleConnTimeout: 30 * time.Second,
		DialContext: func(ctx context.Context, network, address string) (net.Conn, error) {
			conn, err := d.DialContext(ctx, network, address)
			if err != nil {
				return nil, err
			}
			return &watchedConn{Conn: conn}, nil
		},
	}}
}

func (t checkedTransport) RoundTrip(r *http.Request) (*http.Response, error) {
	// One active response per HTTP/1.1 connection. Reset on every reuse.
	h := new(headerWatch)
	trace := &httptrace.ClientTrace{GotConn: func(info httptrace.GotConnInfo) {
		info.Conn.(*watchedConn).current.Store(h)
	}}
	response, err := t.base.RoundTrip(r.WithContext(httptrace.WithClientTrace(r.Context(), trace)))
	if err != nil || r.Method == "HEAD" || (response.StatusCode != 200 && response.StatusCode != 500) {
		return response, err
	}
	// A raw declaration also has to be effective. HTTP/1.0, for example,
	// ignores a chunked encoding and would otherwise accept data until EOF.
	sized := response.ContentLength >= 0 && len(response.TransferEncoding) == 0
	chunked := len(response.TransferEncoding) == 1 && response.TransferEncoding[0] == "chunked"
	if !h.valid.Load() || (!sized && !chunked) {
		// Keep the payload for token accounting, never as a valid completion.
		response.StatusCode = http.StatusBadGateway
		response.Status = "502 Bad Gateway"
	}
	return response, err
}
