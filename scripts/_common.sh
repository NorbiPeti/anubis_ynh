#!/bin/bash

nginx_inc_dir="/etc/nginx/conf.d"
regen_hook_dir="/etc/yunohost/hooks.d/conf_regen"
# This hook runs on each nginx conf regen. Can't use only the app name here because YunoHost removes hooks suffixed with
# $app once the installation is finished.
regen_hook="$regen_hook_dir/95-nginx_${app}_redirect"
nginx_dropin="/etc/systemd/system/nginx.service.d/$app.conf"
tmpfiles_conf="/etc/tmpfiles.d/$app.conf"

anubis_socket_dir="/run/$app"
anubis_socket="$anubis_socket_dir/nginx.sock"
nginx_socket_dir="/run/nginx_$app"
nginx_socket="$nginx_socket_dir/internal.sock"

#=================================================
# SYSTEM CONFIGURATION
#=================================================
install_system_files() {
  # Make sure the folder exists for the nginx socket
  ynh_config_add --template="tmpfiles.conf" --destination="$tmpfiles_conf"
  chmod 644 "$tmpfiles_conf"
  systemd-tmpfiles --create "$tmpfiles_conf"

  # Make sure no stale socket gets left behind as it could prevent nginx from starting
  mkdir -p "$(dirname "$nginx_dropin")"
  ynh_config_add --template="nginx-dropin.conf" --destination="$nginx_dropin"
  chmod 644 "$nginx_dropin"

  ynh_config_add_systemd

  mkdir -p "$nginx_inc_dir/$app"
  ynh_config_add --template="nginx-upstream.conf" --destination="$nginx_inc_dir/anubis-upstream.conf"
  ynh_config_add --template="nginx.inc" --destination="$nginx_inc_dir/$app/anubis-conf.inc"
}

remove_system_files() {
    ynh_safe_rm "$nginx_inc_dir/anubis-upstream.conf"
    ynh_safe_rm "$nginx_inc_dir/$app/anubis-conf.inc"

    ynh_safe_rm "$nginx_dropin"
    rmdir "$(dirname "$nginx_dropin")" 2>/dev/null || true
    ynh_safe_rm "$tmpfiles_conf"
    systemctl daemon-reload

    if nginx -t 2>/dev/null; then
        ynh_systemctl --service=nginx --action=reload
    else
        ynh_print_warn "nginx -t fails after removing $app; check the nginx configuration."
    fi

    ynh_config_remove_systemd
    rmdir "$nginx_socket_dir" 2>/dev/null || true
}

#=================================================
# NGINX REGEN-CONF HOOK
#=================================================

install_hook() {
  mkdir -p $regen_hook_dir
  ynh_config_add --template="regen-hook.sh" --destination="$regen_hook"
  ynh_config_add --template="regen-hook.py" --destination="$install_dir/regen-hook.py"
  chmod +x "$regen_hook"
  ynh_hide_warnings nginx -t
  yunohost tools regen-conf nginx
  ynh_systemctl --service=nginx --action=reload
}

remove_hook() {
  ynh_safe_rm "$regen_hook"
  yunohost tools regen-conf nginx
}
