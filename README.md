# HTTP Web Proxy Server

A Python-based HTTP/1.1 proxy server with caching, built from scratch using raw sockets. Developed as part of a third-year Computer Networks course at the University of Adelaide.

## Overview

The proxy sits between a client and origin server, intercepting HTTP GET requests and serving cached responses where available. On cache misses, it forwards the request to the origin server, caches the response, and returns it to the client.

```
Client → Proxy → Origin Server
              ↓
           Cache (filesystem)
```

This architecture is foundational to understanding web traffic interception — the same principle used in tools like Burp Suite and OWASP ZAP for security testing.

## Features

- Intercepts and forwards HTTP/1.1 GET requests via raw socket connections
- Filesystem-based response caching to reduce latency and server load
- Correct HTTP request/response header parsing
- Handles 404 Not Found responses from origin servers
- Handles 301 and 302 redirects
- Respects `Cache-Control: max-age` headers for cache expiry
- Tested with cURL, telnet, and Wireshark

## Usage

```bash
python Proxy.py localhost 8080
```

Test with cURL:

```bash
# Fetch a remote page via the proxy
curl -iS http://localhost:8080/http://http.badssl.com/

# Test 404 handling
curl -iS http://localhost:8080/http://http.badssl.com/fakefile.html

# Test 301 redirect
curl -iS "http://localhost:8080/http://httpbin.org/redirect-to?url=http://http.badssl.com&status_code=301"

# Test cache-control max-age
curl -iS "http://localhost:8080/http://httpbin.org/cache/3600"
```

Test with telnet:

```bash
telnet localhost 8080
GET http://http.badssl.com HTTP/1.1
```

## Technical Details

- **Language:** Python 3
- **Networking:** Raw BSD sockets (`socket` library only — no `httplib`, `http`, or `SocketServer`)
- **Caching:** Filesystem-based, keyed by URL
- **Protocol:** HTTP/1.1 (RFC 2616)

## Security Relevance

Understanding proxy architecture is directly applicable to web security testing. Intercepting proxies like Burp Suite operate on the same fundamental principles — sitting between client and server to inspect, modify, and replay HTTP traffic. Building one from scratch provides low-level understanding of HTTP request/response structures that underpins web application penetration testing.
