# Forward to anubis
location / {
  include proxy_params_no_auth;
  proxy_set_header X-TLS-SNI-Name $ssl_server_name;
  proxy_pass http://anubis;
}
