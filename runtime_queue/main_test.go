package main

import (
	"bufio"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func setup(t *testing.T) (string, *queue) {
	return setupWithTimeout(t, 30*time.Second)
}

func setupWithTimeout(t *testing.T, timeout time.Duration) (string, *queue) {
	t.Helper()
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		fmt.Fprint(w, r.URL.RequestURI(), string(raw))
	}))
	t.Cleanup(backend.Close)
	q := newQueue(backend.URL)
	q.bodyTimeout = timeout
	s := httptest.NewUnstartedServer(q)
	configure(s.Config)
	s.Start()
	t.Cleanup(s.Close)
	return s.URL, q
}
func client(t *testing.T) *http.Client {
	c := &http.Client{Transport: &http.Transport{}, Timeout: 4 * time.Second}
	t.Cleanup(c.CloseIdleConnections)
	return c
}
func call(c *http.Client, url, path string) string {
	req, _ := http.NewRequest("POST", url+path, strings.NewReader(""))
	if path == "/_research/slot" {
		req.Header.Set("X-Research-Slot", "1")
	}
	if path == "/api/chat" {
		req.Header.Set("X-Research-Reserved", "1")
	}
	r, err := c.Do(req)
	if err != nil {
		return err.Error()
	}
	defer r.Body.Close()
	b, _ := io.ReadAll(r.Body)
	return fmt.Sprintf("%d:%s", r.StatusCode, b)
}
func waitCount(t *testing.T, q *queue, count int64) {
	t.Helper()
	until := time.Now().Add(2 * time.Second)
	for time.Now().Before(until) {
		if q.waiting.Load() == count {
			return
		}
		time.Sleep(time.Millisecond)
	}
	t.Fatalf("wanted %d waiters, got %d", count, q.waiting.Load())
}
func TestFIFOAndMetadata(t *testing.T) {
	url, q := setup(t)
	a, b, c := client(t), client(t), client(t)
	if res := call(a, url, "/_research/slot"); res != "204:" {
		t.Fatal(res)
	}
	order := make(chan string, 2)
	go func() { order <- call(b, url, "/_research/slot") }()
	waitCount(t, q, 1)
	go func() { order <- call(c, url, "/api/generate") }()
	waitCount(t, q, 2)
	r, err := c.Get(url + "/api/ps")
	if err != nil {
		t.Fatal(err)
	}
	data, _ := io.ReadAll(r.Body)
	r.Body.Close()
	if string(data) != "/api/ps" {
		t.Fatal(string(data))
	}
	if res := call(a, url, "/api/chat"); res != "200:/api/chat" {
		t.Fatal(res)
	}
	// The first client can verify residency before the next slot.
	if q.waiting.Load() != 2 {
		t.Fatal("released before close")
	}
	a.CloseIdleConnections()
	if s := <-order; s != "204:" {
		t.Fatal(s)
	}
	if s := call(b, url, "/api/chat"); s != "200:/api/chat" {
		t.Fatal(s)
	}
	b.CloseIdleConnections()
	if s := <-order; s != "200:/api/generate" {
		t.Fatal(s)
	}
}
func TestReleaseOnAbortAndNoSilentReconnection(t *testing.T) {
	url, q := setup(t)
	a, b := client(t), client(t)
	if res := call(a, url, "/_research/slot"); res != "204:" {
		t.Fatal(res)
	}
	b.Timeout = 60 * time.Millisecond
	if res := call(b, url, "/_research/slot"); !strings.Contains(res, "timeout") && !strings.Contains(res, "Timeout") {
		t.Fatal(res)
	}
	waitCount(t, q, 0)
	a.CloseIdleConnections()
	if res := call(a, url, "/api/chat"); !strings.HasPrefix(res, "409:") {
		t.Fatal(res)
	}
	if res := call(a, url, "/api/generate"); res != "200:/api/generate" {
		t.Fatal(res)
	}
}
func TestLegacyStreamingSerializesToEOF(t *testing.T) {
	hold := make(chan struct{})
	defer func() {
		select {
		case <-hold:
		default:
			close(hold)
		}
	}()
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/chat" {
			raw, _ := io.ReadAll(r.Body)
			fmt.Fprintf(w, "%s\n", raw)
			w.(http.Flusher).Flush()
			select {
			case <-hold:
			case <-r.Context().Done():
				return
			}
		}
		fmt.Fprintln(w, "done")
	}))
	defer backend.Close()
	q := newQueue(backend.URL)
	s := httptest.NewUnstartedServer(q)
	configure(s.Config)
	s.Start()
	defer s.Close()
	c := client(t)
	r, err := c.Post(s.URL+"/api/chat", "application/json", strings.NewReader("first"))
	if err != nil {
		t.Fatal(err)
	}
	defer r.Body.Close()
	rd := bufio.NewReader(r.Body)
	line, _ := rd.ReadString('\n')
	if line != "first\n" {
		t.Fatal(line)
	}
	next := make(chan string, 1)
	go func() { next <- call(c, s.URL, "/api/generate") }()
	waitCount(t, q, 1)
	close(hold)
	rest, _ := io.ReadAll(rd)
	if string(rest) != "done\n" || <-next != "200:done\n" {
		t.Fatal("broken stream")
	}
}

func TestUploadDeadline(t *testing.T) {
	for _, reserved := range []bool{true, false} {
		t.Run(fmt.Sprint(reserved), func(t *testing.T) {
			url, q := setupWithTimeout(t, 150*time.Millisecond)
			conn, err := net.DialTimeout("tcp", strings.TrimPrefix(url, "http://"), time.Second)
			if err != nil {
				t.Fatal(err)
			}
			defer conn.Close()
			conn.SetDeadline(time.Now().Add(3 * time.Second))
			if reserved {
				fmt.Fprint(conn, "POST /_research/slot HTTP/1.1\r\nHost: localhost\r\nX-Research-Slot: 1\r\nContent-Length: 0\r\n\r\n")
				r, err := http.ReadResponse(bufio.NewReader(conn), nil)
				if err != nil {
					t.Fatal(err)
				}
				r.Body.Close()
				if r.StatusCode != 204 {
					t.Fatal(r.Status)
				}
				fmt.Fprint(conn, "POST /api/chat HTTP/1.1\r\nHost: localhost\r\nX-Research-Reserved: 1\r\nContent-Length: 100\r\n\r\npartial")
			} else {
				fmt.Fprint(conn, "POST /api/chat HTTP/1.1\r\nHost: localhost\r\nTransfer-Encoding: chunked\r\n\r\na\r\npartial")
			}
			until := time.Now().Add(2 * time.Second)
			for len(q.turn) != 1 && time.Now().Before(until) {
				time.Sleep(time.Millisecond)
			}
			if len(q.turn) != 1 {
				t.Fatal("no active upload")
			}
			next := client(t)
			next.Timeout = 2 * time.Second
			if got := call(next, url, "/_research/slot"); got != "204:" {
				t.Fatal(got)
			}
		})
	}
}

func TestFinishedUploadMayGenerateLongerThanDeadline(t *testing.T) {
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		data, err := io.ReadAll(r.Body)
		if err != nil {
			return
		}
		time.Sleep(150 * time.Millisecond)
		w.Write(data)
	}))
	defer backend.Close()
	q := newQueue(backend.URL)
	q.bodyTimeout = 45 * time.Millisecond
	s := httptest.NewUnstartedServer(q)
	configure(s.Config)
	s.Start()
	defer s.Close()
	c := client(t)
	if got := call(c, s.URL, "/_research/slot"); got != "204:" {
		t.Fatal(got)
	}
	req, _ := http.NewRequest("POST", s.URL+"/api/chat", strings.NewReader("input"))
	req.Header.Set("X-Research-Reserved", "1")
	r, err := c.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer r.Body.Close()
	data, err := io.ReadAll(r.Body)
	if err != nil || r.StatusCode != 200 || string(data) != "input" {
		t.Fatalf("lost generation %s %v", data, err)
	}
}

func TestDelayedPinChecksDoNotReleaseReservedSlot(t *testing.T) {
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/tags" {
			time.Sleep(11 * time.Second)
		}
		fmt.Fprint(w, r.URL.Path)
	}))
	defer backend.Close()
	q := newQueue(backend.URL)
	s := httptest.NewUnstartedServer(q)
	configure(s.Config)
	s.Start()
	defer s.Close()
	a, b, m := client(t), client(t), client(t)
	// Keep the client's pooled socket for the entire metadata exchange.
	a.Transport.(*http.Transport).IdleConnTimeout = 90 * time.Second
	b.Timeout, m.Timeout = 22*time.Second, 20*time.Second
	if got := call(a, s.URL, "/_research/slot"); got != "204:" {
		t.Fatal(got)
	}
	result := make(chan string, 1)
	go func() { result <- call(b, s.URL, "/api/generate") }()
	waitCount(t, q, 1)
	r, err := m.Get(s.URL + "/api/tags")
	if err != nil {
		t.Fatal(err)
	}
	io.Copy(io.Discard, r.Body)
	r.Body.Close()
	if got := call(a, s.URL, "/api/chat"); got != "200:/api/chat" {
		t.Fatal(got)
	}
	if q.waiting.Load() != 1 {
		t.Fatal("released during preflight")
	}
	a.CloseIdleConnections()
	if got := <-result; got != "200:/api/generate" {
		t.Fatal(got)
	}
	if s.Config.IdleTimeout <= 60*time.Second {
		t.Fatal("two bounded pin checks need 60 seconds")
	}
}

func TestInvalidReservedUploadDoesNotHoldSlot(t *testing.T) {
	url, q := setupWithTimeout(t, 150*time.Millisecond)
	conn, err := net.DialTimeout("tcp", strings.TrimPrefix(url, "http://"), time.Second)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	conn.SetDeadline(time.Now().Add(3 * time.Second))
	fmt.Fprint(conn, "POST /_research/slot HTTP/1.1\r\nHost: localhost\r\nX-Research-Slot: 1\r\nContent-Length: 0\r\n\r\n")
	r, err := http.ReadResponse(bufio.NewReader(conn), nil)
	if err != nil {
		t.Fatal(err)
	}
	r.Body.Close()
	if r.StatusCode != 204 || len(q.turn) != 1 {
		t.Fatal("no reservation")
	}
	fmt.Fprint(conn, "POST /api/chat HTTP/1.1\r\nHost: localhost\r\nContent-Length: 20\r\n\r\npartial")
	next := client(t)
	next.Timeout = time.Second
	if got := call(next, url, "/_research/slot"); got != "204:" {
		t.Fatal(got)
	}
}
