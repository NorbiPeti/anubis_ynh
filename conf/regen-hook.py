# This hook takes the nginx domain configuration that YunoHost has generated and modifies it so everything goes through
# Anubis first. The result is treated as the expected configuration, so YunoHost will continue to update it. Does not
# work with manually modified files.

import sys
import os
import re

if len(sys.argv) < 5:
    sys.exit(0)

action = sys.argv[1]
pending_dir = sys.argv[4]

if action != "pre" or not len(pending_dir):
    sys.exit(0)

final_conf_dir = "/etc/nginx/conf.d"
conf_dir=f"{os.path.dirname(pending_dir)}/nginx/{final_conf_dir}"
if not os.path.exists(conf_dir):
    sys.exit(0)

# Make sure the necessary files exist and nginx can load
if not os.path.exists(f"{final_conf_dir}/anubis/anubis-conf.inc") or not os.path.exists(f"{final_conf_dir}/anubis/anubis-upstream.conf"):
    sys.exit(0)

# Install the configuration to the existing server block and add a new one
for domain in ['test.ynh.local']: # TODO: Domain configuration
    # Read file at {conf_dir}/{domain}.conf
    with open(f"{conf_dir}/{domain}.conf", "r") as file:
        contents = file.read()
        if "# Anubis begin" in contents:
            print('Already processed', file=sys.stderr)
            continue
        updated_contents = re.sub(
            rf'^(\s+)(include {re.escape(f"/etc/nginx/conf.d/{domain}.d/*.conf")};)',
            r'\1# Anubis begin\1include /etc/nginx/conf.d/anubis/anubis-conf.inc;\1# Anubis end',
            contents,
            flags=re.MULTILINE
        )

        updated_contents += f"""

server {{
    listen unix:__NGINX_SOCKET__;
    set_real_ip_from unix:;
    real_ip_header X-Real-IP;
    server_name {domain};

    include {final_conf_dir}/{domain}.d/*.conf;
}}
        """

    with open(f"{conf_dir}/{domain}.conf", "w") as file:
        file.write(updated_contents)
