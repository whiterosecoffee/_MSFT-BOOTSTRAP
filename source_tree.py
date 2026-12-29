"""Compute the Git tree identity of an independent path inventory."""
import hashlib


def tree_id(tree):
    rows = []
    for name, item in tree.items():
        mode, oid = ("40000", tree_id(item)) if isinstance(item, dict) else item
        key = (name + ("/" if mode == "40000" else "")).encode()
        rows.append((key, (mode + " " + name).encode() + b"\0" + bytes.fromhex(oid)))
    body = b"".join(row[1] for row in sorted(rows))
    return hashlib.sha1(f"tree {len(body)}\0".encode() + body).hexdigest()
