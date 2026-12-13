from random import choice
from math import erf, sqrt
from re import split as re_split

from app.dto import StatusBetweenSongsResponse, RankObject
from app.graph import Graph


def artist_rate(elo: dict[str, float]) -> dict[str, float]:
    artists = {}
    formatted_elo = {song.replace("Tyler, The Creator", "Tyler The Creator"): score for song, score in elo.items()}
    songs = list(formatted_elo.keys())

    for current_song in songs:
        unformatted_artists = current_song.split(" - ")[-1]
        song_artists = re_split(r'\s*(?:, |&)\s*', unformatted_artists)

        for current_artist in song_artists:
            if current_artist in artists:
                continue

            scores = []
            for song in songs:
                if current_artist in song:
                    scores.append(formatted_elo[song])
            artists[current_artist] = sum(scores) / len(scores)

    return artists

def sort_dict_by_score(scores: dict[str, float], reverse = True) -> list[RankObject]:
    sorted_items = sorted(scores.items(), key=lambda item: item[1], reverse=reverse)
    res = [RankObject(name=key, score=value, old_rank=i + 1) for i, (key, value) in enumerate(sorted_items)]
    return res

def to_rank_only(ranks: list[RankObject]) -> dict[str, int]:
    rank_dict = {}
    for i in range(len(ranks)):
        rank_dict[ranks[i].name] = i + 1
    return rank_dict

def get_certitude(nb_votes: int, nb_songs: int) -> float:
    portion = nb_votes / nb_songs
    cert = 1 - (1 - portion) ** 7
    percentage = round(cert * 100, 2)
    return percentage

def get_status_between_songs(graph: Graph, first_song_id: int, second_song_id: int) -> StatusBetweenSongsResponse:
    first_song = graph[first_song_id]
    second_song = graph[second_song_id]
    if first_song is None or second_song is None:
        return None
    is_better = graph.is_better(first_song_id, second_song_id)
    is_worse = graph.is_worse(first_song_id, second_song_id)
    if is_better and is_worse:
        response = StatusBetweenSongsResponse(message=f"{first_song.name} = {second_song.name}", is_compared=True)
    elif is_better:
        response = StatusBetweenSongsResponse(message=f"{first_song.name} > {second_song.name}", is_compared=True)
    elif is_worse:
        response = StatusBetweenSongsResponse(message=f"{second_song.name} > {first_song.name}", is_compared=True)
    else:
        response = StatusBetweenSongsResponse(message=f"{first_song.name} et {second_song.name} n'ont jamais été comparé", is_compared=False)
    return response

def get_next_song(graph: Graph, song_id: int, ignore_song_id: int = -1) -> str | None:
    current_song = graph[song_id]
    if current_song is None:
        return None
    next_songs = set()

    # search for a better next song
    for i in current_song.better_songs:
        for j in graph[i].worse_songs:
            if j == song_id:
                continue
            if j == ignore_song_id:
                continue
            if graph.is_better(song_id, j):
                continue
            if graph.is_worse(song_id, j):
                continue
            next_songs.add(j)

    # search for a worse next song
    for i in current_song.worse_songs:
        for j in graph[i].better_songs:
            if j == song_id:
                continue
            if j == ignore_song_id:
                continue
            is_better = graph.is_better(song_id, j)
            is_worse = graph.is_worse(song_id, j)
            if is_better ^ is_worse: # xor
                continue
            next_songs.add(j)

    if len(next_songs) == 0:
        return None
    if len(next_songs) == 1:
        return next_songs.pop()
    graph_len = len(graph)
    current_mean = current_song.mean(graph_len)
    current_variance = current_song.variance(graph_len)
    best_ids: list[int] = []
    best_score = -1.0
    for other_song_id in next_songs:
        other_song = graph[other_song_id]
        if other_song is None:
            continue
        other_mean = other_song.mean(graph_len)
        other_variance = other_song.variance(graph_len)
        z = (other_mean - current_mean) / sqrt(current_variance + other_variance + 1e-9)
        p_better = 0.5 * (1 + erf(z / sqrt(2)))
        score = p_better * (1 - p_better)  # max when 50/50
        if score > best_score + 1e-9:
            best_ids, best_score = [other_song_id], score
        elif abs(score - best_score) <= 1e-9:
            best_ids.append(other_song_id)

    if not best_ids:
        return None
    return graph[choice(best_ids)].name
