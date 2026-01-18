import socket
from urllib.parse import urlparse, parse_qs



AUTO_CLOSE_HTML = """\
HTTP/1.1 200 OK
Content-Type: text/html

<!DOCTYPE html>
<html>
<head>
    <title>Authentication Complete</title>
    <script>
        // Close window when page loads
        window.onload = function() {
            window.close();
        };
    </script>
</head>
<body>
    Authentication successful. You can close this tab.
</body>
</html>
"""

def run_auth_listener(hosturl,portnum,auth_key):

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((hosturl, portnum))
        s.listen(1)

      

        conn, addr = s.accept()
        with conn:
            request_data = conn.recv(4096).decode()

            # First line of HTTP request
            request_line = request_data.split("\r\n")[0]
            method, path, _ = request_line.split(" ")

            # Parse query params
            parsed = urlparse(path)
            query_params = parse_qs(parsed.query)

            # Get auth_code if present
            auth_code = query_params.get(auth_key, [None])[0]

            conn.sendall(AUTO_CLOSE_HTML.encode())

            return auth_code

     

