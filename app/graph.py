class MusicNode:
    def __init__(self):
        self.name = ""
        self.better_songs: set[int] = set()
        self.worse_songs: set[int] = set()
        self.deepness: int = 0
        self.nb_upvotes: int = 0
        self.nb_downvotes: int = 0

    def get_low(self) -> int:
        res = self.nb_downvotes
        return res

    def get_high(self, graph_len: int) -> int:
        res = graph_len - 1 - self.nb_upvotes
        return res

    def mean(self, graph_len: int) -> float:
        lo = self.get_low()
        hi = self.get_high(graph_len)
        res = (lo + hi) / 2
        return res

    def variance(self, graph_len: int) -> float:
        lo = self.get_low()
        hi = self.get_high(graph_len)
        res = pow(hi - lo + 1, 2) / 12
        return res


class Graph:
    def __init__(self):
        self._adjacency_list: dict[int, MusicNode] = {}

    def __len__(self):
        return len(self._adjacency_list)

    def __getitem__(self, item: int) -> MusicNode | None:
        return self._adjacency_list.get(item, None)

    def keys(self):
        return self._adjacency_list.keys()

    def values(self):
        return self._adjacency_list.values()

    def items(self):
        return self._adjacency_list.items()

    def create_edge(self, better_song: int, worse_song: int) -> bool:
        is_vote_done = False
        if better_song not in self._adjacency_list:
            self._adjacency_list[better_song] = MusicNode()
        if worse_song not in self._adjacency_list:
            self._adjacency_list[worse_song] = MusicNode()

        if worse_song not in self._adjacency_list[better_song].worse_songs:
            self._adjacency_list[better_song].worse_songs.add(worse_song)
            is_vote_done = True
        if better_song not in self._adjacency_list[worse_song].better_songs:
            self._adjacency_list[worse_song].better_songs.add(better_song)
            is_vote_done = True

        if better_song in self._adjacency_list[worse_song].worse_songs:
            self._adjacency_list[worse_song].worse_songs.remove(better_song)
        if worse_song in self._adjacency_list[better_song].better_songs:
            self._adjacency_list[better_song].better_songs.remove(worse_song)

        return is_vote_done

    def remove_edge(self, song1: int, song2: int):
        if song1 in self._adjacency_list[song2].worse_songs:
            self._adjacency_list[song2].worse_songs.remove(song1)
        if song1 in self._adjacency_list[song2].better_songs:
            self._adjacency_list[song2].better_songs.remove(song1)
        if song2 in self._adjacency_list[song1].worse_songs:
            self._adjacency_list[song1].worse_songs.remove(song2)
        if song2 in self._adjacency_list[song1].better_songs:
            self._adjacency_list[song1].better_songs.remove(song2)

    def remove_node(self, song_id: int):
        node = self._adjacency_list.pop(song_id, None)
        if node is None:
            return
        for other_id in node.better_songs:
            if other_id in self._adjacency_list:
                self._adjacency_list[other_id].worse_songs.discard(song_id)
        for other_id in node.worse_songs:
            if other_id in self._adjacency_list:
                self._adjacency_list[other_id].better_songs.discard(song_id)

    def is_node_exist(self, node: int) -> bool:
        res = node in self._adjacency_list
        return res

    def is_better(self, first_node_id: int, second_node_id: int) -> bool:
        if not self.is_node_exist(first_node_id):
            return False
        if not self.is_node_exist(second_node_id):
            return False

        visited: set[int] = set()
        stack = [first_node_id]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            for node_id in self._adjacency_list[current].worse_songs:
                if node_id == second_node_id:
                    return True
                if node_id not in visited:
                    stack.append(node_id)
        return False

    def is_worse(self, first_node_id: int, second_node_id: int) -> bool:
        return self.is_better(second_node_id, first_node_id)

    def rename_node(self, node_id: int, node_name: str):
        if self.is_node_exist(node_id):
            self._adjacency_list[node_id].name = node_name

    def get_name(self, index: int) -> str:
        res = self._adjacency_list.get(index, MusicNode()).name
        return res

    def get_number_of_upvotes(self, song_id: int) -> int:
        if self.is_node_exist(song_id):
            nb_votes = len(self._adjacency_list[song_id].worse_songs)
            return nb_votes
        return 0

    def get_number_of_downvotes(self, song_id: int) -> int:
        if self.is_node_exist(song_id):
            nb_votes = len(self._adjacency_list[song_id].better_songs)
            return nb_votes
        return 0

    def sort_graph(self) -> dict[str, float]:
        if not self._adjacency_list: # if empty
            return {}
        rates: dict[str, float] = {}
        votes: dict[int, tuple[int, int]] = {}

        max_upvotes = 0
        max_downvotes = 0
        for song_id, song in self._adjacency_list.items():
            current_upvotes = song.nb_upvotes
            current_downvotes = song.nb_downvotes
            votes[song_id] = (current_upvotes, current_downvotes)
            max_upvotes = max(current_upvotes, max_upvotes)
            max_downvotes = max(current_downvotes, max_downvotes)

        for song_index, nb_vote in votes.items():
            score = self._adjacency_list[song_index].nb_upvotes
            if max_upvotes > 0:
                score += (nb_vote[0] / max_upvotes)
            if max_downvotes > 0:
                score -= (nb_vote[1] / max_downvotes)
            rates[self.get_name(song_index)] = score

        return rates

    def get_deepnesses(self):
        visited: dict[int, int] = {}
        visiting = set()

        def get_deepness(node_id: int) -> int:
            if node_id in visited:
                return visited[node_id]
            if node_id in visiting:
                return 0
            if not self._adjacency_list[node_id]:
                visited[node_id] = 0
                return 0

            visiting.add(node_id)

            max_deepness = 0
            for n in self._adjacency_list[node_id].worse_songs:
                deepness = get_deepness(n) + 1
                max_deepness = max(max_deepness, deepness)

            visiting.remove(node_id)
            visited[node_id] = max_deepness
            return max_deepness

        for song_id in self._adjacency_list.keys():
            if song_id not in visited:
                get_deepness(song_id)
            self._adjacency_list[song_id].deepness = visited[song_id]

    def get_nb_upvotes(self):
        visited: dict[int, set[int]] = {}
        visiting = set()

        def get_descendants(node_id: int) -> set[int]:
            if node_id in visited:
                return visited[node_id]
            if node_id in visiting:
                return set()
            if not self._adjacency_list[node_id]:
                visited[node_id] = set()
                return set()

            visiting.add(node_id)

            descendants = set()
            for n in self._adjacency_list[node_id].worse_songs:
                descendants.add(n)
                new_descendants = get_descendants(n)
                descendants.update(new_descendants)

            visiting.remove(node_id)
            visited[node_id] = descendants
            return descendants

        for song_id in self._adjacency_list.keys():
            if song_id not in visited:
                get_descendants(song_id)
            self._adjacency_list[song_id].nb_upvotes = len(visited[song_id])

    def get_nb_downvotes(self):
        visited: dict[int, set[int]] = {}
        visiting = set()

        def get_ancestors(node_id: int) -> set[int]:
            if node_id in visited:
                return visited[node_id]
            if node_id in visiting:
                return set()
            if not self._adjacency_list[node_id]:
                visited[node_id] = set()
                return set()

            visiting.add(node_id)

            ancestors = set()
            for n in self._adjacency_list[node_id].better_songs:
                ancestors.add(n)
                new_ancestors = get_ancestors(n)
                ancestors.update(new_ancestors)

            visiting.remove(node_id)
            visited[node_id] = ancestors
            return ancestors

        for song_id in self._adjacency_list.keys():
            if song_id not in visited:
                get_ancestors(song_id)
            self._adjacency_list[song_id].nb_downvotes = len(visited[song_id])
