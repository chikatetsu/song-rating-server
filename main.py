from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from os import getenv

from app.dto import RateRequest, MergeRequest, StatusRequest, RateUpResponse, RankResponse, SongInfoResponse, StatusBetweenSongsResponse
from app.rates_cache import RatesCache
from app.service import get_certitude, get_status_between_songs, get_next_song


load_dotenv()
AUTH_TOKEN = getenv("AUTH_TOKEN", "")
IS_DEV = getenv("DEV") is not None

cache = RatesCache()

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    cache.db.disconnect()

app = FastAPI(
    lifespan=lifespan,
    docs_url="/docs" if IS_DEV else None,
    redoc_url="/redoc" if IS_DEV else None,
    openapi_url="/openapi.json" if IS_DEV else None,
)
security = HTTPBearer(auto_error=False)

def verify_bearer_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if AUTH_TOKEN == "":
        return True
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing Authorization Header")
    if credentials.credentials != AUTH_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid token")
    return True

@app.get("/rate", dependencies=[Depends(verify_bearer_token)])
def get_rate() -> RankResponse:
    global cache
    scores = cache.get_song_rates()
    res = RankResponse(ranks=scores)
    return res

@app.post("/rate", dependencies=[Depends(verify_bearer_token)])
def rate_up(data: RateRequest) -> RateUpResponse:
    global cache
    if data.better_song == "" or data.worse_song == "":
        raise HTTPException(status_code=422, detail="Some parameters are empty")
    success = cache.vote(data.better_song, data.worse_song)
    if not success:
        raise HTTPException(status_code=400, detail="An error occured when creating one of the song")
    res = RateUpResponse(response=f"{data.better_song} > {data.worse_song}")
    return res

@app.get("/rate/{song}", dependencies=[Depends(verify_bearer_token)])
def get_rates(song: str) -> SongInfoResponse:
    global cache
    song_id = cache.db.get_id_by_song_name(song)
    if not song_id or not cache.rates.is_node_exist(song_id):
        raise HTTPException(status_code=404, detail=f"No song with the name \"{song}\" were found")
    graph_rank = cache.get_graph_rank_of(song)
    elo_rank = cache.get_elo_rank_of(song)
    elo_score = cache.elo_ranking.scores[song]
    nb_upvotes = cache.rates[song_id].nb_upvotes
    nb_downvotes = cache.rates[song_id].nb_downvotes
    certitude = get_certitude(nb_upvotes + nb_downvotes, len(cache.rates))
    res = SongInfoResponse(graph_rank=graph_rank, elo_rank=elo_rank, elo_score=elo_score, nb_upvotes=nb_upvotes, nb_downvotes=nb_downvotes, certitude=certitude)
    return res

@app.post("/status", dependencies=[Depends(verify_bearer_token)])
def status(data: StatusRequest) -> StatusBetweenSongsResponse:
    global cache
    first_song_id = cache.db.get_id_by_song_name(data.first_song)
    second_song_id = cache.db.get_id_by_song_name(data.second_song)
    if not first_song_id and not second_song_id:
        raise HTTPException(status_code=404, detail=f"\"{data.first_song}\" and \"{data.second_song}\" doesn't exist")
    elif not first_song_id:
        raise HTTPException(status_code=404, detail=f"\"{data.first_song}\" doesn't exist")
    elif not second_song_id:
        raise HTTPException(status_code=404, detail=f"\"{data.second_song}\" doesn't exist")
    is_first_song_exists = cache.rates.is_node_exist(first_song_id)
    is_second_song_exists = cache.rates.is_node_exist(second_song_id)
    if not is_first_song_exists and not is_second_song_exists:
        raise HTTPException(status_code=404, detail=f"{data.first_song} and {data.second_song} weren't found in graph")
    elif not is_first_song_exists:
        raise HTTPException(status_code=404, detail=f"No song with the name \"{data.first_song}\" were found in graph")
    elif not is_second_song_exists:
        raise HTTPException(status_code=404, detail=f"No song with the name \"{data.second_song}\" were found in graph")
    res = get_status_between_songs(cache.rates, first_song_id, second_song_id)
    return res

@app.get("/is_song_exist/{song}", dependencies=[Depends(verify_bearer_token)])
def is_song_exist(song: str):
    global cache
    song_id = cache.db.get_id_by_song_name(song)
    if not song_id or not cache.rates.is_node_exist(song_id):
        raise HTTPException(status_code=404, detail=f"No song with the name \"{song}\" were found")
    return Response(status_code=200)

@app.get("/elo", dependencies=[Depends(verify_bearer_token)])
def get_elo() -> RankResponse:
    global cache
    scores = cache.get_elo_scores()
    res = RankResponse(ranks=scores)
    return res

@app.get("/artist", dependencies=[Depends(verify_bearer_token)])
def get_artist_rate() -> RankResponse:
    global cache
    scores = cache.get_artist_rates()
    res = RankResponse(ranks=scores)
    return res

@app.get("/next_song/{current_song}/last_song/{last_song}", response_model=None, dependencies=[Depends(verify_bearer_token)])
def next_song_with_last(current_song: str, last_song: str) -> str | Response:
    global cache
    current_song_id = cache.db.get_id_by_song_name(current_song)
    last_song_id = cache.db.get_id_by_song_name(last_song)
    if not current_song_id:
        raise HTTPException(status_code=404, detail=f"\"{current_song}\" doesn't exist")
    if not last_song_id:
        raise HTTPException(status_code=404, detail=f"\"{last_song}\" doesn't exist")
    res = get_next_song(cache.rates, current_song_id, last_song_id)
    if res is None:
        return Response(status_code=204)
    return res

@app.get("/next_song/{current_song}", response_model=None, dependencies=[Depends(verify_bearer_token)])
def next_song(current_song: str) -> str | Response:
    global cache
    song_id = cache.db.get_id_by_song_name(current_song)
    if not song_id:
        raise HTTPException(status_code=404, detail=f"\"{current_song}\" doesn't exist")
    res = get_next_song(cache.rates, song_id)
    if res is None:
        return Response(status_code=204)
    return res

@app.delete("/song/", dependencies=[Depends(verify_bearer_token)])
def delete_empty_song():
    return delete_song("")

@app.delete("/song/{song}", dependencies=[Depends(verify_bearer_token)])
def delete_song(song: str):
    global cache
    song_id = cache.db.get_id_by_song_name(song)
    if not song_id:
        raise HTTPException(status_code=404, detail=f"\"{song}\" doesn't exist")
    res = cache.delete_song(song_id)
    return res

@app.post("/merge", dependencies=[Depends(verify_bearer_token)])
def merge(data: MergeRequest):
    global cache
    if data.song == "" or data.alias == "":
        raise HTTPException(status_code=422, detail="Some parameters are empty")
    song_id = cache.db.get_id_by_song_name(data.song)
    alias_id = cache.db.get_id_by_song_name(data.alias)
    if not song_id:
        raise HTTPException(status_code=404, detail=f"\"{data.song}\" doesn't exist")
    if not alias_id:
        raise HTTPException(status_code=404, detail=f"\"{data.alias}\" doesn't exist")
    is_successful = cache.merge_songs(song_id, alias_id)
    if not is_successful:
        raise HTTPException(status_code=404, detail=f"\"{data.song}\" or \"{data.alias}\" were not found")
    return Response(status_code=200)
