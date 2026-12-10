#!/usr/bin/env python3
"""Read Group Jobs with a read-only Google identity; publish approved contact fields only."""
import datetime as dt
import json
import os
import re
from pathlib import Path

from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession

SHEET_ID = "1Z7RrsoEdxLm7JeBpL2ujAhubBuPMMLZ0RDjtRDfDG5k"
ROOT = "https://sheets.googleapis.com/v4/spreadsheets/" + SHEET_ID
OUT = Path("onboarding/contacts.json")
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
REQUIRED = {"inventory_manager", "safety_lead", "safety_walkthrough",
            "potentiostat_governor", "safety_signers", "final_signers",
            "group_coordinator", "website", "pi"}

def clean(value):
    return str(value or "").strip()

def normalized(value):
    return clean(value).casefold()

def row4(row):
    return (list(row) + [""] * 4)[:4]

def request(session, url, params=None):
    response = session.get(url, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

def read_rows(session, tab):
    safe_tab = "'" + tab.replace("'", "''") + "'"
    return request(session, ROOT + "/values/" + safe_tab + "!A:D").get("values", [])

def resolve(jobs_rows, member_rows, role_rows):
    if not jobs_rows or [normalized(x) for x in row4(jobs_rows[0])] != ["category", "job", "name", "notes"]:
        raise ValueError("Unexpected Group Jobs header")
    if not member_rows or [normalized(x) for x in row4(member_rows[0])][:3] != ["alias in group jobs", "full name", "professional email"]:
        raise ValueError("Unexpected Member Directory header")
    if not role_rows or normalized(row4(role_rows[0])[0]) != "role id":
        raise ValueError("Unexpected Onboarding Roles header")
    jobs, members, roles = {}, {}, {}
    for row in jobs_rows[1:]:
        _, job, alias, _ = row4(row)
        key = normalized(job)
        if not key:
            continue
        if key in jobs:
            raise ValueError("Duplicate job title")
        jobs[key] = clean(alias)
    for row in member_rows[1:]:
        alias, name, email, approval = map(clean, row4(row))
        key = normalized(alias)
        if not key:
            continue
        if key in members:
            raise ValueError("Duplicate member alias")
        approval = approval.upper()
        if approval not in ("YES", "NAME ONLY", "NO", ""):
            raise ValueError("Invalid publication approval")
        if approval == "YES" and email and not re.fullmatch(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+", email):
            raise ValueError("Invalid approved professional email")
        members[key] = (name, email, approval)
    for row in role_rows[1:]:
        key, job, explicit, label = map(clean, row4(row))
        if not key:
            continue
        if not re.fullmatch(r"[a-z0-9_]+", key) or key in roles or not label or (job and explicit):
            raise ValueError("Invalid role mapping")
        raw = jobs.get(normalized(job), "") if job else explicit
        aliases = list(dict.fromkeys(normalized(a) for a in raw.split("/") if clean(a)))
        people, unresolved = [], 0
        for alias in aliases:
            name, email, approval = members.get(alias, ("", "", ""))
            if not name or approval not in ("YES", "NAME ONLY"):
                unresolved += 1
                continue
            people.append({"name": name, "email": email if approval == "YES" else ""})
        status = "vacant" if not aliases else "incomplete" if unresolved else "assigned"
        roles[key] = {"label": label, "people": people, "unresolved": unresolved, "status": status}
    if not REQUIRED <= roles.keys():
        raise ValueError("Required role mapping missing")
    return roles

def main():
    credentials = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON"]), scopes=SCOPES)
    session = AuthorizedSession(credentials)
    metadata = request(session, ROOT, {"fields": "sheets(properties(title))"})
    years = [s["properties"]["title"] for s in metadata["sheets"] if re.fullmatch(r"20\d\d", s["properties"]["title"])]
    tab = os.environ.get("GROUP_JOBS_TAB") or (max(years) if years else "")
    if not tab:
        raise ValueError("No current Group Jobs tab")
    roles = resolve(read_rows(session, tab), read_rows(session, "Member Directory"), read_rows(session, "Onboarding Roles"))
    now = dt.datetime.now(dt.timezone.utc)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    unchanged = old.get("roles") == roles and old.get("sourceTab") == tab
    if unchanged and old.get("verifiedAt"):
        then = dt.datetime.fromisoformat(old["verifiedAt"].replace("Z", "+00:00"))
        if now - then < dt.timedelta(hours=24):
            print("No contact changes; existing verification timestamp is recent.")
            return
    payload = {"schema": 1, "sourceTab": tab, "verifiedAt": now.isoformat(), "roles": roles}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    print("Contact snapshot generated; no private source rows logged.")

if __name__ == "__main__":
    main()
