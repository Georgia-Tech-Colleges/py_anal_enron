    con.execute(
        f"""
        CREATE OR REPLACE TABLE scope AS
        SELECT e.message_id,
               CASE
                   WHEN e.mailbox IN (SELECT mailbox FROM seed_mailbox) THEN 'seed_mailbox'
                   WHEN e.sender IN (SELECT address FROM people) THEN 'sender'
                   ELSE 'recipient'
               END AS keep_reason
        FROM emails e
        WHERE e.date_ok
          AND e.date_utc >= TIMESTAMPTZ '{cfg["window_start"]}'
          AND e.date_utc <  TIMESTAMPTZ '{cfg["window_end"]}'
          AND (
              e.mailbox IN (SELECT mailbox FROM seed_mailbox)
              OR e.sender IN (SELECT address FROM people)
              OR EXISTS (
                  SELECT 1 FROM unnest(e.recipients) u(r)
                  WHERE r IN (SELECT address FROM people)
              )
          )
        """
