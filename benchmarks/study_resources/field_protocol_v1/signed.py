"""Score the bound archive using only pre-registered public review keys."""
import argparse
import json
from pathlib import Path
import re

from .free import load, open_grade, require, scored, trial


def checker(configuration, manifest, provider, view, review_sha256):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    require(set(configuration) == {"manifest_sha256", "plan_sha256", "provider", "view", "reviewers"},
            "Unknown trust policy")
    require(configuration["manifest_sha256"] == manifest and configuration["plan_sha256"] == review_sha256
            and configuration["provider"] == provider and configuration["view"] == view,
            "Registered scope differs from the requested run")
    keys, used = {}, set()
    for identity, entry in configuration["reviewers"].items():
        require(set(entry) == {"public_hex", "slots"} and identity.strip(), "Bad identity record")
        raw = entry["public_hex"]
        slots = entry["slots"]
        require(isinstance(slots, list) and slots and all(type(slot) is int and slot in (1, 2, 3)
                for slot in slots), "Invalid reviewer assignment")
        require(re.fullmatch("[0-9a-f]{64}", raw) and raw not in used, "Bad or reused public key")
        keys[identity] = (Ed25519PublicKey.from_public_bytes(bytes.fromhex(raw)), set(slots))
        used.add(raw)

    def verify(payload, signature):
        protocol, kind, claim = json.loads(payload)
        require((protocol, kind) == ("open-grade-v1", "signed"), "Wrong application")
        identity = claim["reviewer_id"]
        require(identity in keys and claim["plan_sha256"] == review_sha256, "Unregistered reviewer or plan")
        key, slots = keys[identity]
        require(claim["slot"] in slots and re.fullmatch("[0-9a-f]{128}", signature), "Unauthorized vote")
        try:
            key.verify(bytes.fromhex(signature), payload)
        except InvalidSignature:
            return None
        return identity
    return verify


def main(Panel):
    panel = Panel()
    VIEWS, PLAN = panel.views, panel.manifest
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("receipts", "opening", "review", "votes", "trust"):
        cli.add_argument("--" + arg, required=True, type=Path)
    cli.add_argument("--trust-sha256", required=True)
    cli.add_argument("--provider", required=True, choices=trial.PROVIDERS)
    cli.add_argument("--view", choices=VIEWS, default="native")
    args = cli.parse_args()
    require(trial.sha(args.trust.read_bytes()) == args.trust_sha256, "Unregistered trust file")
    config = load(args.trust)
    plan = load(args.review)
    votes = load(args.votes)
    require(type(votes) is list, "Signed receipts must form a JSON array")
    digest = plan["plan_sha256"] if plan else None
    verify = checker(config, trial.sha(PLAN.read_bytes()), args.provider, args.view, digest)
    result = scored(panel, args.receipts, args.provider, args.view, args.opening, plan, votes, verify, digest)
    if result["pending"]:
        result["needs_third"] = open_grade.grade(plan, votes, verify)["needs_third"]
    print(json.dumps(result, ensure_ascii=False, indent=2))
