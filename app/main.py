import argparse
import os
import re
import socket  # noqa: F401
import threading


def read_request(client_socket: socket.socket):
    request_headers_list = []
    req_headers: dict[bytes, bytes] = {}
    method = b""
    url_path = b""
    request_line = b""
    req_body = b""
    if (data := client_socket.recv(1024)) and (b"\r\n\r\n" in data):
        request_line_headers, req_body = data.split(b"\r\n\r\n", maxsplit=1)

        if request_line_headers:
            request_line, *request_headers_list = request_line_headers.split(b"\r\n")

        if request_line:
            request_line_splitted = request_line.split(b" ")

            if request_headers_list:
                # Utilisation du max_split pour split au premier ":"
                for header in request_headers_list:
                    if b":" in header:
                        k, v = header.split(b":", maxsplit=1)
                        req_headers[k.lower()] = v.strip()

            if len(request_line_splitted) == 3:
                method, url_path, _version = request_line_splitted

    return method, url_path, req_headers, req_body


def route_request(
    method: bytes,
    url_path: bytes,
    req_headers: dict[bytes, bytes],
    req_body: bytes,
    file_folder: str,
):
    status_line = b"HTTP/1.1 404 Not Found"
    response_headers: dict[str, str] = {}
    response_body = b""
    if method == b"GET":
        if url_path == b"/":
            status_line = b"HTTP/1.1 200 OK"
            response_headers = {}
            response_body = b""
        elif url_path.startswith(b"/echo/"):
            status_line = b"HTTP/1.1 200 OK"
            to_echo = url_path[len(b"/echo/") :]
            response_headers = {"Content-Type": "text/plain"}
            response_body = to_echo
        elif url_path == b"/user-agent":
            user_agent = req_headers.get(b"user-agent")

            if user_agent:
                status_line = b"HTTP/1.1 200 OK"
                response_headers = {"Content-Type": "text/plain"}
                response_body = user_agent
        elif url_path.startswith(b"/files/") and file_folder:
            file_name = url_path[len(b"/files/") :].decode("utf-8")
            if os.path.exists(f"{file_folder}{file_name}"):
                status_line = b"HTTP/1.1 200 OK"
                # size = os.path.getsize(file_folder + file_name)

                with open(f"{file_folder}{file_name}", "r") as file:
                    content = file.read()

                response_headers = {"Content-Type": "application/octet-stream"}
                response_body = content.encode("utf-8")
    elif method == b"POST":
        if url_path.startswith(b"/files/"):
            content = req_body.decode("utf-8")
            file_name = url_path[len(b"/files/") :].decode("utf-8")
            print("filename: ", file_name)
            # handle file creation
            with open(f"{file_folder}/{file_name}", "w+") as f:
                f.write(content)

            if os.path.exists(f"{file_folder}/{file_name}"):
                with open(f"{file_folder}/{file_name}", "r") as f:
                    check_content = f.read()

                    if check_content == content:
                        status_line = b"HTTP/1.1 201 Created"
                        response_headers = {}
                        response_body = b""
                    else:
                        status_line = b"HTTP/1.1 500 Internal Server Error"
            else:
                status_line = b"HTTP/1.1 500 Internal Server Error"

    return status_line, response_headers, response_body


def build_reponse(status_line: bytes, res_headers: dict[str, str], body: bytes = b""):

    res_headers["Content-Length"] = str(len(body))
    response_headers = "\r\n".join(
        f"{key}: {value}" for key, value in res_headers.items()
    ).encode("utf-8")

    # Return assemblage
    return status_line + b"\r\n" + response_headers + b"\r\n\r\n" + body


def handle_client(client_socket: socket.socket, file_folder: str) -> None:
    # status_line = b"HTTP/1.1 404 Not Found\r\n"
    # request_headers_list = []
    # request_headers: dict[bytes, bytes] = {}
    # method = b""
    # url_path = b""
    # version = b""
    # request_line = b""
    # response_headers = b"Content-Length: 0\r\n"
    # response_body = b""

    # if (data := client_socket.recv(1024)) and (b"\r\n\r\n" in data):
    #     request_line_headers, body = data.split(b"\r\n\r\n", maxsplit=1)

    #     print("request_line_headers: ", request_line_headers)
    #     print("Request body: ", body)

    #     if request_line_headers:
    #         request_line, *request_headers_list = request_line_headers.split(b"\r\n")

    #     print("Only request line: ", request_line)
    #     print("Only request headers: ", request_headers_list)

    #     if request_line:
    #         request_line_splitted = request_line.split(b" ")

    #         if request_headers_list:
    #             # Utilisation du max_split pour split au premier ":"
    #             for header in request_headers_list:
    #                 if b":" in header:
    #                     k, v = header.split(b":", maxsplit=1)
    #                     request_headers[k.lower()] = v.strip()
    #         print("Headers dictionnary: ", request_headers)

    #         if len(request_line_splitted) == 3:
    #             method, url_path, _version = request_line_splitted
    method, url_path, req_headers, req_body = read_request(client_socket)
    status_line, res_headers, res_body = route_request(
        method, url_path, req_headers, req_body, file_folder=file_folder
    )
    response = build_reponse(status_line, res_headers, res_body)

    # if method == b"POST" and url_path.startswith(b"/files/"):
    #     # Test le post : curl -v --data "12345" -H "Content-Type: application/octet-stream" http://localhost:4221/files/file_123
    #     # handle endpoint with "startwith"
    #     content = body.decode("utf-8")
    #     file_name = url_path[len(b"/files/") :].decode("utf-8")
    #     print("filename: ", file_name)
    #     # handle file creation
    #     with open(f"{file_folder}/{file_name}", "w+") as f:
    #         f.write(content)

    #     if os.path.exists(f"{file_folder}/{file_name}"):
    #         with open(f"{file_folder}/{file_name}", "r") as f:
    #             check_content = f.read()

    #             if check_content == content:
    #                 status_line = b"HTTP/1.1 201 Created"
    #                 response_headers = b"Content-Length: 0\r\n"
    #                 response_body = b""
    #             else:
    #                 status_line = b"HTTP/1.1 500 Internal Server Error\r\n\r\n"
    #     else:
    #         status_line = b"HTTP/1.1 500 Internal Server Error\r\n\r\n"

    #         # handle file writing
    #     # handle response : status_line uniquement => si seulement le fichier existe et est rempli => sinon code 500 Internal Server Error

    # elif method == b"GET":
    #     if url_path == b"/":
    #         status_line = b"HTTP/1.1 200 OK"
    #         response_headers = b""
    #         response_body = b""

    #     elif url_path == b"/user-agent":
    #         user_agent = request_headers.get(b"user-agent")

    #         if user_agent:
    #             status_line = b"HTTP/1.1 200 OK"
    #             response_headers = (
    #                 b"Content-Type: text/plain\r\n"
    #                 + b"Content-Length: "
    #                 + str(len(user_agent)).encode("ascii")
    #                 + b"\r\n"
    #             )
    #             response_body = request_headers.get(b"user-agent")

    #     elif url_path.startswith(b"/echo/"):
    #         status_line = b"HTTP/1.1 200 OK"
    #         to_echo = url_path[len(b"/echo/") :]
    #         response_headers = (
    #             b"Content-Type: text/plain\r\n"
    #             + b"Content-Length: "
    #             + str(len(to_echo)).encode("ascii")
    #             + b"\r\n"
    #         )
    #         response_body = to_echo

    #     elif url_path.startswith(b"/files/") and file_folder:
    #         file_name = url_path[len(b"/files/") :].decode("utf-8")
    #         if os.path.exists(f"{file_folder}{file_name}"):
    #             status_line = b"HTTP/1.1 200 OK"
    #             # size = os.path.getsize(file_folder + file_name)

    #             with open(f"{file_folder}{file_name}", "r") as file:
    #                 content = file.read()

    #             response_headers = (
    #                 b"Content-Type: application/octet-stream\r\n"
    #                 + b"Content-Length: "
    #                 + str(len(content)).encode("ascii")
    #                 + b"\r\n"
    #             )
    #             response_body = content.encode("utf-8")

    # response = status_line + b"\r\n" + response_headers + b"\r\n" + response_body

    client_socket.sendall(response)


def main():

    # server_socket écoute les demandes de connexions entrantes (une sorte de réceptionniste)
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)

    # uv run python -m app.main --directory "$PWD/tmp/" pour run curl -i --max-time 3 http://localhost:4221/files/foo
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=str)
    args = parser.parse_args()

    # Ici le serveur accepte la connexion et alloue un canal dédié avec .accept stocké dans le socket_client
    # (avec par lequel la communication va s'effectuer ; lien entre le socket du navigateur et un socket créé par le serveur en conséquence pour communiquer)
    while True:
        client_socket, client_adress = server_socket.accept()  # wait for client
        print("Client address: ", client_adress)
        threading.Thread(
            target=handle_client, args=(client_socket, args.directory)
        ).start()


if __name__ == "__main__":
    main()
