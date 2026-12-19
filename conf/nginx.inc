# Forward to anubis
location / {
  proxy_set_header Host $host;
  proxy_set_header X-Real-IP $remote_addr;
  proxy_set_header X-TLS-SNI-Name $ssl_server_name;
  proxy_set_header X-Forwarded-Proto $scheme;
  proxy_pass http://anubis;
}
