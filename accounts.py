"""Stores each signed-in person's answers in Supabase, one row per person."""

TABLE = "user_answers"  # Created by supabase_table.sql.


# shortcut: each save replaces the person's whole list, so two open tabs can
# overwrite each other. Use one row per answer if that starts to matter.
class AccountStore:
    def __init__(self, client):
        self.client = client

    def load(self, user_id):
        """Return this person's answers, or None if they never saved any."""
        query = self.client.table(TABLE).select("answers").eq("user_id", user_id)
        rows = query.execute().data
        if rows:
            return rows[0]["answers"]
        return None

    def save(self, user_id, answers):
        row = {"user_id": user_id, "answers": answers}
        self.client.table(TABLE).upsert(row).execute()

    def delete(self, user_id):
        self.client.table(TABLE).delete().eq("user_id", user_id).execute()
