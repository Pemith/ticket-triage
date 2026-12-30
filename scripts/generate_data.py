"""Generate synthetic IT tickets. All names, emails and numbers are fabricated."""
import csv
import random
from pathlib import Path

ISSUES = {
    "network": [
        "the VPN keeps disconnecting", "I cannot connect to the office wifi",
        "internet is very slow on our floor", "the shared drive is unreachable from home",
        "DNS lookup fails for internal sites", "the network switch port seems dead",
        "video calls drop because of packet loss", "remote desktop times out over VPN",
    ],
    "security": [
        "I received a suspicious email asking for my password", "I clicked a phishing link",
        "there are login alerts from another country", "antivirus flagged malware on my machine",
        "my account may be compromised", "a ransom note appeared on the screen",
        "someone sent a fake invoice pretending to be our director",
        "unknown MFA prompts keep appearing on my phone",
    ],
    "application": [
        "the payroll system shows an error when I submit", "the CRM crashes on startup",
        "I cannot export reports from the finance app", "the HR portal returns a blank page",
        "Excel add-in stopped working after the update", "the ticketing tool will not save changes",
        "our ERP is throwing a database timeout", "the licence for the design software expired",
    ],
    "hardware": [
        "my laptop will not power on", "the monitor flickers constantly",
        "the printer is jammed and shows a fault light", "my keyboard has stuck keys",
        "the laptop battery drains in an hour", "the docking station is not detecting screens",
        "the laptop fan is very loud and it overheats", "the headset microphone is broken",
    ],
}
OPENERS = ["Hi team,", "Hello,", "Urgent:", "Good morning,", "", "FYI,"]
CONTEXT = [
    "since this morning", "after restarting", "and it is blocking my work",
    "for the second time this week", "before a client meeting", "", "",
]
NAMES = ["Nimal Test", "Asha Sample", "Kamal Demo", "Priya Example"]


def make_ticket(team, rng):
    name = rng.choice(NAMES)
    email = name.lower().replace(" ", ".") + "@example.com"
    signature = rng.choice(["", f"Regards, {name}", f"Contact {email}", "Call 077-000-0000"])
    parts = [rng.choice(OPENERS), rng.choice(ISSUES[team]), rng.choice(CONTEXT), signature]
    return " ".join(p for p in parts if p)


def main(rows_per_team=250, seed=42):
    rng = random.Random(seed)
    rows = [(make_ticket(t, rng), t) for t in ISSUES for _ in range(rows_per_team)]
    rows = sorted(set(rows))
    rng.shuffle(rows)
    out = Path(__file__).resolve().parents[1] / "data" / "tickets.csv"
    with out.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "team"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
