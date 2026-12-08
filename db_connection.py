from json import load as json_load
from sqlite3 import connect as sqlite_connect

from app.graph import Graph


class DBConnection:
    def __init__(self):
        self._connection = sqlite_connect("rank.sqlite", check_same_thread=False)
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._cursor = self._connection.cursor()

    def commit(self):
        self._connection.commit()

    def load_db_from_json(self):
        with open("rates_graph.json", "r", encoding="utf-8") as f:
            rates_graph = json_load(f)

        visited = {}
        for node, songs in rates_graph.items():
            if node not in visited:
                node_id = self.insert_song(node)
                visited[node] = node_id
            else:
                node_id = visited[node]

            for song in songs:
                if song not in visited:
                    song_id = self.insert_song(song)
                    visited[song] = song_id
                else:
                    song_id = visited[song]
                self.insert_vote(node_id, song_id, commit=False)
        self.commit()

    def load_graph(self) -> Graph:
        self._cursor.execute("SELECT better_id, worse_id FROM vote")
        rows = self._cursor.fetchall()
        graph = Graph()
        for row in rows:
            graph.create_edge(row[0], row[1])
        self._cursor.execute("SELECT id, name FROM song")
        rows = self._cursor.fetchall()
        for row in rows:
            graph.rename_node(int(row[0]), row[1])
        return graph

    def get_song_by_id(self, song_id: int) -> str:
        self._cursor.execute("SELECT name FROM song WHERE id = ?", (song_id,))
        song = self._cursor.fetchone()[0]
        return song

    def get_id_by_song_name(self, song_name: str) -> int | None:
        self._cursor.execute("SELECT id FROM song WHERE name = ?", (song_name,))
        fetch = self._cursor.fetchone()
        if not fetch:
            return None
        song_id = int(fetch[0])
        return song_id

    def get_all_songs(self) -> dict[int, str]:
        self._cursor.execute("SELECT id, name FROM song")
        rows = self._cursor.fetchall()
        songs: dict[int, str] = {}
        for row in rows:
            songs[int(row[0])] = row[1]
        return songs

    def insert_vote(self, better_id: int, worse_id: int, commit: bool = True) -> bool:
        try:
            self._cursor.execute("INSERT OR IGNORE INTO vote (better_id, worse_id) VALUES (?, ?)", (better_id, worse_id))
            if commit:
                self._connection.commit()
            return True
        except Exception as _:
            self._connection.rollback()
            return False

    def insert_song(self, song: str) -> int | None:
        try:
            self._cursor.execute("INSERT OR IGNORE INTO song (name) VALUES (?)", (song,))
            self._connection.commit()
            self._cursor.execute("SELECT id FROM song WHERE name = ?", (song,))
            song_id = self._cursor.fetchone()[0]
            return song_id
        except Exception as _:
            self._connection.rollback()
            return None

    def delete_vote(self, first_song_id: int, second_song_id: int, commit: bool = True) -> bool:
        try:
            self._cursor.execute("DELETE FROM vote WHERE better_id = ? AND worse_id = ?", (first_song_id, second_song_id))
            self._cursor.execute("DELETE FROM vote WHERE better_id = ? AND worse_id = ?", (second_song_id, first_song_id))
            if commit:
                self._connection.commit()
            return True
        except Exception as _:
            self._connection.rollback()
            return False

    def delete_song(self, song_id: int, commit: bool = True) -> bool:
        try:
            self._cursor.execute("DELETE FROM song WHERE id = ?", (song_id,))
            self._cursor.execute("DELETE FROM vote WHERE better_id = ? OR worse_id = ?", (song_id, song_id))
            if commit:
                self._connection.commit()
            return True
        except Exception as _:
            self._connection.rollback()
            return False

    def disconnect(self):
        self._cursor.close()
        self._connection.close()


if __name__ == "__main__":
    db = DBConnection()
    db.load_db_from_json()
    db.disconnect()
