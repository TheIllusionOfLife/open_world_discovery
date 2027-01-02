// Loopback-only, one shared inference at a time. No model or prompt logging.
package main

import (
	"context"
	"encoding/json"
	"io"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

type key struct{}
type connection struct {
	owner *queue
	used  bool
	wait  time.Duration
}
type queue struct {
	bodyTimeout  time.Duration
	writeTimeout time.Duration
	backend      *httputil.ReverseProxy
	turn         chan struct{}
	waiting      atomic.Int64
}

func newQueue(address string) *queue {
	target, err := url.Parse(address)
	if err != nil {
		panic(err)
	}
	proxy := &httputil.ReverseProxy{
		Rewrite: func(r *httputil.ProxyRequest) {
			r.SetURL(target)
			r.Out.Host = r.In.Host
			r.Out.Header.Del("X-Research-Reserved")
			r.Out.Header.Del("X-Research-Slot")
		},
		Transport:     &http.Transport{MaxIdleConnsPerHost: 8, IdleConnTimeout: 30 * time.Second},
		FlushInterval: -1,
	}
	return &queue{writeTimeout: 30 * time.Second, bodyTimeout: 30 * time.Second, backend: proxy, turn: make(chan struct{}, 1)}
}

// HTTP/1.1 never runs two handlers concurrently on the same connection.
// A reservation lasts through the caller's context check. A crash or idle
// timeout closes the connection and gives the slot back to the next client.
func configure(s *http.Server) {
	var slots sync.Map
	// Allow two separate 30-second pin checks and time for the durable marker.
	s.IdleTimeout = 75 * time.Second
	s.ReadHeaderTimeout = 10 * time.Second
	s.ConnContext = func(ctx context.Context, c net.Conn) context.Context {
		state := new(connection)
		slots.Store(c, state)
		return context.WithValue(ctx, key{}, state)
	}
	s.ConnState = func(c net.Conn, state http.ConnState) {
		if state == http.StateClosed || state == http.StateHijacked {
			if v, ok := slots.LoadAndDelete(c); ok {
				if q := v.(*connection).owner; q != nil {
					<-q.turn
				}
			}
		}
	}
}

// A rejected request may not have reached upload.Read. Prevent net/http
// from waiting for an unfinished body while this connection owns the slot.
func reject(w http.ResponseWriter, message string, code int) {
	w.Header().Set("Connection", "close")
	_ = http.NewResponseController(w).SetReadDeadline(time.Now())
	http.Error(w, message, code)
}

func (q *queue) enter(w http.ResponseWriter, r *http.Request) bool {
	defer q.waiting.Add(-1)
	if q.waiting.Add(1) > 96 {
		reject(w, "inference queue full", 503)
		return false
	}
	select {
	case q.turn <- struct{}{}:
		if r.Context().Err() != nil {
			<-q.turn
			return false
		}
		return true
	case <-r.Context().Done():
		return false
	}
}

// Arm the read deadline only when the body is being consumed. Clearing it
// at EOF keeps net/http's disconnect watcher alive during long generations.
type upload struct {
	io.ReadCloser
	controller *http.ResponseController
	timeout    time.Duration
}

func (u *upload) Read(p []byte) (int, error) {
	if u.timeout > 0 {
		if err := u.controller.SetReadDeadline(time.Now().Add(u.timeout)); err != nil {
			return 0, err
		}
		u.timeout = 0
	}
	n, err := u.ReadCloser.Read(p)
	if err == io.EOF {
		if clearErr := u.controller.SetReadDeadline(time.Time{}); clearErr != nil {
			return n, clearErr
		}
	}
	return n, err
}

func (q *queue) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	t := time.Now()
	c := r.Context().Value(key{}).(*connection)
	if r.Body != nil && r.Body != http.NoBody {
		r.Body = &upload{ReadCloser: r.Body, controller: http.NewResponseController(w), timeout: q.bodyTimeout}
	}
	switch r.URL.Path {
	case "/_research/status":
		if r.Method != "GET" || r.ContentLength != 0 {
			reject(w, "expected a status GET", 400)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "active": len(q.turn), "waiting": q.waiting.Load()})
		return
	case "/_research/slot":
		if r.Method != "POST" || r.ContentLength != 0 || r.Close || c.owner != nil || r.Header.Get("Origin") != "" || r.Header.Get("X-Research-Slot") != "1" {
			reject(w, "expected a fresh local keepalive reservation", 400)
			return
		}
		if !q.enter(w, r) {
			return
		}
		c.owner = q
		c.wait = time.Since(t)
		w.Header().Set("X-Research-Wait-Ns", strconv.FormatInt(c.wait.Nanoseconds(), 10))
		w.WriteHeader(http.StatusNoContent)
		return
	}
	if r.Method == "GET" || r.Method == "HEAD" || r.Method == "OPTIONS" || r.URL.Path == "/api/show" {
		q.backend.ServeHTTP(boundedWriter{ResponseWriter: w, timeout: q.writeTimeout}, r)
		return
	}
	var waited time.Duration
	if c.owner != nil {
		if c.used || r.Header.Get("X-Research-Reserved") != "1" {
			reject(w, "one inference per reservation", 409)
			return
		}
		c.used = true
		waited = c.wait
	} else {
		if r.Header.Get("X-Research-Reserved") != "" {
			reject(w, "lost reservation", 409)
			return
		}
		// Read even chunked and large bodies before waiting so net/http can
		// observe a disconnect. Do not enqueue abandoned uploads or retry POSTs.
		if r.Body != nil && r.Body != http.NoBody {
			body, err := bufferBody(r.Body)
			if err != nil {
				reject(w, "incomplete request", 400)
				return
			}
			defer body.Close()
			r.Body = io.NopCloser(body)
		}
		if !q.enter(w, r) {
			return
		}
		defer func() { <-q.turn }()
		waited = time.Since(t)
	}
	w.Header().Set("X-Research-Wait-Ns", strconv.FormatInt(waited.Nanoseconds(), 10))
	start := time.Now()
	defer func() {
		log.Printf("reserved=%t queue_ms=%d service_ms=%d cancelled=%t", c.used, waited.Milliseconds(), time.Since(start).Milliseconds(), r.Context().Err() != nil)
	}()
	q.backend.ServeHTTP(boundedWriter{ResponseWriter: w, timeout: q.writeTimeout}, r)
}
func main() {
	s := &http.Server{Addr: "127.0.0.1:11434", Handler: newQueue("http://127.0.0.1:11435")}
	configure(s)
	log.Fatal(s.ListenAndServe())
}
