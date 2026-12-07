#!/usr/bin/env python3
"""Replace Namecheap's parking records with the website's GitHub Pages records."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

import requests


DOMAIN = "chessbestnextmove.com"
PAGES_HOST = "ciscoriordan.github.io"
PAGES_REPO = f"ciscoriordan/{DOMAIN}"
PAGES_IPS = [f"185.199.{octet}.153" for octet in range(108, 112)]
ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if (ROOT / "CNAME").read_text().strip() != DOMAIN:
        raise SystemExit("This script only manages the new primary domain.")

    config = Path.home() / ".config/namecheap"
    user = os.environ.get("NAMECHEAP_USER") or (config / "user").read_text().strip()
    key = os.environ.get("NAMECHEAP_API_KEY") or (config / "api.key").read_text().strip()
    ip = requests.get("https://api.ipify.org", timeout=15).text.strip()
    credentials = {"ApiUser": user, "UserName": user, "ApiKey": key, "ClientIp": ip}
    sld, tld = DOMAIN.rsplit(".", 1)

    def api(command, parameters):
        response = requests.post("https://api.namecheap.com/xml.response", timeout=30,
                                 data={**credentials, "Command": command, **parameters})
        response.raise_for_status()
        root = ET.fromstring(response.content)
        errors = [e.get("Number") for e in root.findall(".//{*}Error")]
        if errors:
            raise SystemExit(f"Namecheap {command} failed with codes {', '.join(errors)}")
        return root

    info = api("namecheap.domains.getInfo", {"DomainName": DOMAIN}).find(".//{*}DomainGetInfoResult")
    if info is None or info.get("IsOwner") != "true" or info.get("Status") != "Ok":
        raise SystemExit("The domain must be active in this Namecheap account.")

    def read_hosts():
        result = api("namecheap.domains.dns.getHosts", {"SLD": sld, "TLD": tld}).find(
            ".//{*}DomainDNSGetHostsResult")
        if result is None or result.get("IsUsingOurDNS") != "true":
            raise SystemExit("The domain must use Namecheap DNS.")
        return result.attrib, [row.attrib for row in result.findall("{*}host")]

    settings, previous = read_hosts()
    keep = []
    for record in previous:
        name, kind, address = record["Name"], record["Type"], record["Address"].rstrip(".")
        if name not in {"@", "www"} or kind not in {"A", "AAAA", "CNAME", "ALIAS", "URL", "URL301", "FRAME"}:
            keep.append(record)
            continue
        parking = (name, kind, address) in {
            ("@", "URL", f"http://www.{DOMAIN}/"), ("www", "CNAME", "parkingpage.namecheap.com")
        }
        pages = ((name == "@" and kind == "A" and address in PAGES_IPS)
                 or (name, kind, address) == ("www", "CNAME", PAGES_HOST))
        if not parking and not pages:
            raise SystemExit(f"Found an existing website record for {name}.")
    desired = keep + [{"Name": "@", "Type": "A", "Address": address, "TTL": "300"}
                      for address in PAGES_IPS]
    desired.append({"Name": "www", "Type": "CNAME", "Address": PAGES_HOST, "TTL": "300"})

    def identity(rows):
        return sorted((r["Name"], r["Type"], r["Address"].rstrip(".")) for r in rows)

    if not args.apply:
        print(f"Plan for {DOMAIN}. Set the GitHub Pages IPv4 and www records. Preserve {len(keep)} other records.")
        return
    pages = json.loads(subprocess.check_output(["gh", "api", f"repos/{PAGES_REPO}/pages"], text=True))
    if pages["cname"] != DOMAIN:
        raise SystemExit("Assign the custom domain to the GitHub Pages site before changing DNS.")
    receipt = ROOT / "build/domain"
    receipt.mkdir(parents=True, exist_ok=True)
    (receipt / "namecheap-before.json").write_text(json.dumps({"settings": settings, "hosts": previous}, indent=2))
    if identity(previous) != identity(desired):
        parameters = {"SLD": sld, "TLD": tld}
        if settings.get("EmailType"):
            parameters["EmailType"] = settings["EmailType"]
        for index, record in enumerate(desired, 1):
            for source, target in [("Name", "HostName"), ("Type", "RecordType"), ("Address", "Address"),
                                   ("TTL", "TTL"), ("MXPref", "MXPref")]:
                if source in record:
                    parameters[f"{target}{index}"] = record[source]
        applied = api("namecheap.domains.dns.setHosts", parameters).find(".//{*}DomainDNSSetHostsResult")
        if applied is None or applied.get("IsSuccess") != "true":
            raise SystemExit("Namecheap did not confirm the DNS update.")
    settings_after, current = read_hosts()
    if identity(current) != identity(desired) or settings_after.get("EmailType") != settings.get("EmailType"):
        raise SystemExit("Namecheap readback differs from the requested records or mail service.")
    (receipt / "namecheap-after.json").write_text(json.dumps({"settings": settings_after, "hosts": current}, indent=2))
    print(f"Verified DNS for {DOMAIN}. Preserved {len(keep)} other records and the existing mail service.")


if __name__ == "__main__":
    main()
