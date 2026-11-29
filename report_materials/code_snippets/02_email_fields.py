def _row(payload, message_id, cfg):
    headers = payload.get("headers") or {}
    mailbox = (headers.get("x-origin") or "").strip().upper() or None
    folder = headers.get("x-folder") or ""
    text = payload.get("text") or ""
    dt = parse_date(payload.get("date"))
    sender_items = payload.get("from") or []
    sender = clean_address((sender_items[0] or {}).get("address")) if sender_items else None
    return {
        "message_id": message_id,
        "mailbox": mailbox,
        "folder": folder,
        "is_sent": is_sent_folder(folder),
        "date_utc": dt.isoformat() if dt else None,
        "date_ok": date_is_ok(dt, cfg["plausible_start"], cfg["plausible_end"]),
        "sender": sender,
        "recipients": recipient_list(payload.get("to"), payload.get("cc")),
        "subject": payload.get("subject"),
        "text": text,
        "new_text": split_new_text(text),
        "body_hash": body_hash(text, message_id, cfg["dedup_min_chars"]),
    }
