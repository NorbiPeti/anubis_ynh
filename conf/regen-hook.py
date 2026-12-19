# This hook takes the nginx domain configuration that YunoHost has generated and modifies it so everything goes through
# Anubis first. The result is treated as the expected configuration, so YunoHost will continue to update it. Does not
# work with manually modified files.
import subprocess
import sys
import os
import re
import yaml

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
if not os.path.exists(f"{final_conf_dir}/anubis/anubis-conf.inc") or not os.path.exists(f"{final_conf_dir}/anubis-upstream.conf"):
    sys.exit(0)

result = subprocess.run(['yunohost', 'domain', 'list'], capture_output=True, text=True)
if result.returncode != 0:
    print(f"Error running yunohost command: {result.stderr}", file=sys.stderr)
    sys.exit(0)

data = yaml.safe_load(result.stdout)
domains = data.get('domains', [])

# Install the configuration to the existing server block and add a new one
for domain in domains:
    # Read file at {conf_dir}/{domain}.conf
    with open(f"{conf_dir}/{domain}.conf", "r") as file:
        contents = file.read()
        if "# Anubis begin" in contents:
            print('Already processed', file=sys.stderr)
            continue
        updated_contents = re.sub(
            rf'^\s+(include {re.escape(f"/etc/nginx/conf.d/{domain}.d/*.conf")};)',
            """
    # Anubis begin
    include /etc/nginx/conf.d/anubis/anubis-conf.inc;
    # Anubis end
                """,
            contents,
            flags=re.MULTILINE
        )

        # Ssowat needs to run after Anubis to make sure it doesn't redirect for .within-website
        updated_contents = re.sub(
            rf'^\s+access_by_lua_file /usr/share/ssowat/access.lua;\n',
            '',
            updated_contents,
            flags=re.MULTILINE
        )

        updated_contents += f"""

server {{
    listen unix:__NGINX_SOCKET__;
    set_real_ip_from unix:;
    real_ip_header X-Real-IP;
    server_name {domain};
    
    access_by_lua_file /usr/share/ssowat/access.lua;

    include {final_conf_dir}/{domain}.d/*.conf;
}}
        """

    with open(f"{conf_dir}/{domain}.conf", "w") as file:
        file.write(updated_contents)

    # Some apps rely on the original scheme but the connection with Anubis is always unencrypted so replace it
    for filename in os.listdir(f"{conf_dir}/{domain}.d/"):
        if not filename.endswith(".conf"):
            continue

        with open(f"{conf_dir}/{domain}.d/{filename}", "r") as file:
            contents = file.read()

        with open(f"{conf_dir}/{domain}.d/{filename}", "w") as file:
            file.write(contents.replace('$scheme', '$real_scheme'))