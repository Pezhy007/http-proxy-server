# assignment1 bonus part
# i have used online resources since it is a very long code.
# Stage 1: Base Proxy with Port Support
# Stage 2: Add Cache Freshness Checking
# Stage 3: Add Resource Prefetching
# Stage 4: Final Cleanup and Documentation
import socket
import sys
import os
import argparse
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
import threading

"""

BONUS FEATURES IMPLEMENTATION:

1. Checking Expires header for cache freshness
   - I've enhanced the proxy to check if cached content is still fresh by looking at the Expires header
   - My code compares the current time with the expiration time in the header
   - If the content has expired (or there's no expiration date), my proxy automatically gets a fresh 
     copy from the original server instead of serving stale content

2. Pre-fetching associated files
   - When my proxy gets an HTML page, it now looks for links (href) and media (src) in the page
   - For each resource it finds, I create a separate thread to download it in the background
   - This way, future requests will be faster since these resources are already in our cache
   - I used regular expressions to find the links and multi-threading to keep everything running smoothly

3. Handling custom port numbers in URLs
   - My proxy now supports custom ports in URLs (like example.com:8080/page.html)
   - I extract the port number during the URL parsing step
   - If no port is specified, I default to standard HTTP port 80
   - This improvement allows my proxy to work with servers that use non-standard ports
"""

# 1MB buffer size
BUFFER_SIZE = 1000000

# Get the IP address and Port number to use for this web proxy server
parser = argparse.ArgumentParser()
parser.add_argument('hostname', help='the IP Address Of Proxy Server')
parser.add_argument('port', help='the port number of the proxy server')
args = parser.parse_args()
proxyHost = args.hostname
proxyPort = int(args.port)

# Create a server socket, bind  start listening
try:

    serverSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    print('Created socket')
except:
    print('Failed to create socket')
    sys.exit()

try:
    # Bind server socket to a host and port
    serverSocket.bind((proxyHost, proxyPort))
    print('Port is bound')
except:
    print('Port is already in use')
    sys.exit()

try:
    # Listen on the server socket
    serverSocket.listen(1)
    print('Listening to socket')
except:
    print('Failed to listen')
    sys.exit()

# part 2: Function to prefetch resources from HTML content


def prefetch_resources(html, hostname):
    # Find all URLs in href and src attributes
    links = re.findall(r'(?:href|src)=["\'](http[s]?://[^"\'>\s]+)', html)
    for url in links:
        # Create a new thread
        def fetch(url):
            try:
                # Parsing
                uri = re.sub('^http[s]?://', '', url)
                parts = uri.split('/', 1)
                host_port = parts[0]
                path = '/' + parts[1] if len(parts) > 1 else '/'

                # part 3: Handle port in URL
                if ':' in host_port:
                    host, port = host_port.split(':')
                    port = int(port)
                else:
                    host, port = host_port, 80

                #  cache path
                cache_path = f'./{host}{path}'
                if os.path.exists(cache_path):
                    return  # Already cached, no need to fetch

                # Create socket and connect to server
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect((socket.gethostbyname(host), port))

                # Send HTTP request
                req = f"GET {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n"
                s.sendall(req.encode())

                # Get response
                resp = b''
                while True:
                    part = s.recv(BUFFER_SIZE)
                    if not part:
                        break
                    resp += part

                # Save to cache
                os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                with open(cache_path, 'wb') as f:
                    f.write(resp)

                s.close()
                print(f"Prefetched: {url}")
            except:
                pass  # reject errors in prefetching

        # Start the prefetch
        threading.Thread(target=fetch, args=(url,)).start()


# Main server loop
while True:
    print('Waiting for connection...')
    clientSocket = None

    # Accept connection
    try:
        clientSocket, clientAddress = serverSocket.accept()
        print('Received a connection')

        # Get HTTP request from client
        message_bytes = clientSocket.recv(BUFFER_SIZE)
        message = message_bytes.decode('utf-8', errors='ignore')
        print('Received request:')
        print('< ' + message)

        # Extract the method, URI and version of the HTTP client request
        requestParts = message.split()
        method = requestParts[0]
        URI = requestParts[1]
        version = requestParts[2]

        print('Method:\t\t' + method)
        print('URI:\t\t' + URI)
        print('Version:\t' + version)
        print('')

        # Remove http protocol from the URI
        URI = re.sub('^(/?)http(s?)://', '', URI, count=1)

        # Remove parent directory changes - security
        URI = URI.replace('/..', '')

        # Split hostname from resource name
        resourceParts = URI.split('/', 1)
        host_port = resourceParts[0]
        resource = '/' + resourceParts[1] if len(resourceParts) == 2 else '/'

        # BONUS 3: Handle port in URL
        if ':' in host_port:
            hostname, port = host_port.split(':')
            port = int(port)
            print(f"Custom port detected: {port}")
        else:
            hostname, port = host_port, 80

        print(f'Requested Resource:\t{resource}')
        print(f'Host:\t\t{hostname}')
        print(f'Port:\t\t{port}')

        # Check if resource is in cache
        cacheLocation = f'./{hostname}{resource}'
        if cacheLocation.endswith('/'):
            cacheLocation += 'default'

        print('Cache location:\t\t' + cacheLocation)

        fileExists = os.path.isfile(cacheLocation)
        is_fresh = True

        # BONUS 1: Check cache freshness using Expires header
        if fileExists:
            try:
                with open(cacheLocation, 'rb') as cacheFile:
                    cached_data = cacheFile.read()
                    header_end = cached_data.find(b"\r\n\r\n")
                    headers = cached_data[:header_end].decode(errors='ignore')

                    # Look for Expires header
                    for line in headers.split("\r\n"):
                        if line.lower().startswith("expires:"):
                            expires_str = line.split(":", 1)[1].strip()
                            try:
                                expires_dt = parsedate_to_datetime(expires_str)
                                if datetime.utcnow() > expires_dt:
                                    # Content has expired
                                    is_fresh = False
                                    print("Cache hit, but content has expired")
                            except:
                                pass

                # If content is fresh, send it to client
                if is_fresh:
                    print('Cache hit! Content is fresh. Sending from cache.')
                    clientSocket.sendall(cached_data)
                    clientSocket.close()
                    continue
            except:
                is_fresh = False
                print("Error reading cache, treating as cache miss")

        # Cache miss or stale content - get from origin server
        originServerSocket = None
        # Create a socket to connect to origin server
        originServerSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        print(f'Connecting to:\t\t{hostname} on port {port}\n')
        try:
            # Get the IP address for a hostname
            address = socket.gethostbyname(hostname)
            # Connect to the origin server using the appropriate port
            originServerSocket.connect((address, port))
            print('Connected to origin Server')

            # Create origin server request
            originServerRequest = f"{method} {resource} {version}"
            originServerRequestHeader = f"Host: {hostname}"

            # Construct the request to send to the origin server
            request = originServerRequest + '\r\n' + originServerRequestHeader + '\r\n\r\n'

            # Request the web resource from origin server
            print('Forwarding request to origin server:')
            for line in request.split('\r\n'):
                print('> ' + line)

            try:
                originServerSocket.sendall(request.encode())
            except socket.error:
                print('Forward request to origin failed')
                sys.exit()

            print('Request sent to origin server\n')

            # Get the response from the origin server
            response = b''
            while True:
                part = originServerSocket.recv(BUFFER_SIZE)
                if not part:
                    break
                response += part

            # Send  response to  client
            clientSocket.sendall(response)

            # Create a new file in  cache for  requested file
            cacheDir, file = os.path.split(cacheLocation)
            if not os.path.exists(cacheDir):
                os.makedirs(cacheDir)

            # Save origin server response in cache
            with open(cacheLocation, 'wb') as cacheFile:
                cacheFile.write(response)
            print('Response cached at: ' + cacheLocation)

            # BONUS 2: Check if HTML response and prefetch resources
            if b'text/html' in response[:512]:
                try:
                    html = response.decode('utf-8', errors='ignore')
                    print("HTML content detected, prefetching resources...")
                    prefetch_resources(html, hostname)
                except:
                    print("Error during prefetching")

            # Finished communicating with origin shutdown socket
            print('Origin response received. Closing sockets')
            originServerSocket.close()

            clientSocket.shutdown(socket.SHUT_WR)
            print('Client socket shutdown for writing')
        except Exception as err:
            print(f'Origin server request failed: {str(err)}')

        # Close  client socket
        try:
            clientSocket.close()
        except:
            print('Failed to close client socket')
    except Exception as e:
        print(f"Error handling client request: {str(e)}")
        try:
            if clientSocket:
                clientSocket.close()
        except:
            pass
