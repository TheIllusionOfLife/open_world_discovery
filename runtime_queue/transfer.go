package main

import (
	"bytes"
	"io"
	"net/http"
	"os"
	"time"
)

// Limit only a blocked downstream write. A slow model may legitimately take
// much longer to emit its next token. ReverseProxy uses FlushError for streams.
type boundedWriter struct {
	wait string
	http.ResponseWriter
	timeout time.Duration
}

func (w boundedWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }

// ReverseProxy clears the header map after forwarding an interim response.
// Publish exactly our own wait counter on the final response.
func (w boundedWriter) WriteHeader(code int) {
	if code >= 200 && w.wait != "" {
		w.Header().Set("X-Research-Wait-Ns", w.wait)
	}
	w.ResponseWriter.WriteHeader(code)
}

func (w boundedWriter) Write(p []byte) (int, error) {
	c := http.NewResponseController(w.ResponseWriter)
	if err := c.SetWriteDeadline(time.Now().Add(w.timeout)); err != nil {
		return 0, err
	}
	defer c.SetWriteDeadline(time.Time{})
	return w.ResponseWriter.Write(p)
}

func (w boundedWriter) FlushError() error {
	c := http.NewResponseController(w.ResponseWriter)
	if err := c.SetWriteDeadline(time.Now().Add(w.timeout)); err != nil {
		return err
	}
	defer c.SetWriteDeadline(time.Time{})
	return c.Flush()
}

// Keep at most the first MiB in memory per legacy request. Larger bodies
// use a private file unlinked before any content is written (loopback Mac).
func bufferBody(body io.ReadCloser) (io.ReadCloser, error) {
	defer body.Close()
	const limit = 1 << 20
	b, err := io.ReadAll(io.LimitReader(body, limit+1))
	if err != nil {
		return nil, err
	}
	if len(b) <= limit {
		return io.NopCloser(bytes.NewReader(b)), nil
	}

	f, err := os.CreateTemp("", "ollama-upload-*")
	if err != nil {
		return nil, err
	}
	if err = os.Remove(f.Name()); err == nil {
		_, err = io.Copy(f, io.MultiReader(bytes.NewReader(b), body))
	}
	if err == nil {
		_, err = f.Seek(0, io.SeekStart)
	}
	if err != nil {
		f.Close()
		return nil, err
	}
	return f, nil
}
