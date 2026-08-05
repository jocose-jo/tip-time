import pymongo
from pymongo import MongoClient
from env import MONGO_CONNECTION_URL
from formatting import format_time_delta, calculate_in_game_time
from enum import Enum
from datetime import datetime


cluster = MongoClient(MONGO_CONNECTION_URL)
db = cluster["TipTimeTest"]
runtime_collection = db["RunTimes"]
user_collection = db["Users"]
rdw_game_collection = db["RDWGames"]
bets_collection = db["Bets"]


class GameStatus(Enum):
    PENDING = 1
    IN_PROGRESS = 2
    COMPLETE = 3
    CANCELED = 4
    FAILED = 5


def fetch_all_users():
    all_user_ids = [result for result in user_collection.find({})]
    return all_user_ids


def save_new_user(user):
    user_query = {"_id": user.id}
    if user_collection.count_documents(user_query) == 0:
        post = {"_id": user.id, "name": user.name, "strikes": 0, "coins": 500}
        response = user_collection.insert_one(post)
        return response.inserted_id
    return False


def fetch_user(user_id):
    user_query = {"_id": user_id}
    return user_collection.find_one(user_query)


def find_or_create_user(user, username=None):
    user_id = user.id
    user_query = {"_id": user_id}
    if user_collection.count_documents(user_query) == 0:
        user_id = save_new_user(user)
    else:
        if username:
            user_collection.update_one(user_query, {'$set': {'name': username}})
    user = fetch_user(user_id)
    return user


def update_user_strikes(user, plus_minus, quantity):
    user_id, current_strikes = user["_id"], user["strikes"]
    new_value = current_strikes + quantity if plus_minus == "plus" else max(current_strikes - quantity, 0)
    user_query = {"_id": user_id}
    response = user_collection.update_one(user_query, {'$set': {'strikes': new_value}})
    return response.acknowledged, new_value


def add_new_rdw_game(game_name, emoji=None):
    game_query = {"lowerName": game_name.lower()}
    if rdw_game_collection.count_documents(game_query) == 0:
        post = {"name": game_name, "lowerName": game_name.lower(), "emoji": emoji or "🎮"}
        rdw_game_collection.insert_one(post)
        return True
    return False


def destroy_rdw_game(game_name):
    game_query = {"lowerName": game_name.lower()}
    if rdw_game_collection.count_documents(game_query) > 0:
        rdw_game_collection.delete_one(game_query)
        return True
    return False


def fetch_rdw_games():
    results = [result["name"] for result in rdw_game_collection.find({}, ["name"])]
    return results


def start_rdw_run(users, start_time, custom_games=None):
    game_names = custom_games or fetch_rdw_games()

    # Fetch emojis for each game
    game_data = []
    for game_name in game_names:
        game_doc = rdw_game_collection.find_one({"lowerName": game_name.lower()})
        emoji = game_doc.get("emoji", "🎮") if game_doc else "🎮"
        game_data.append({
            "name": game_name,
            "emoji": emoji,
            "start": None,
            "end": None,
            "status": "PENDING"
        })

    new_rdw_run = {
        "_id": int(datetime.now().timestamp()),
        "users": users,
        "status": "IN-PROGRESS",
        "start": start_time,
        "end": None,
        "total_time": None,
        "game_data": game_data,
        "custom_games": bool(custom_games)
    }
    response = runtime_collection.insert_one(new_rdw_run)
    return new_rdw_run


def fetch_rdw_run(run_id):
    run_query = {"_id": run_id}
    return runtime_collection.find_one(run_query)


def fetch_fastest_rdw_runs(amount=10):
    return runtime_collection.find({"status": "COMPLETE"}).sort("total_time", pymongo.ASCENDING).limit(amount)


def fetch_rdw_run_or_create(run_id, users, start_time, custom_games=None):
    rdw_run = fetch_rdw_run(run_id)
    if not rdw_run:
        rdw_run = start_rdw_run(users, start_time, custom_games=custom_games)
    return rdw_run


def update_rdw_run(run_id, status, time, total_time):
    run_query = {"_id": run_id}
    if status == "COMPLETE":
        runtime_collection.update_one(run_query, {'$set': {"end": time, "status": status, "total_time": total_time[0], "in_game_time": total_time[1]}})
    elif status == "CANCELED":
        # do something else, maybe reset to pending?
        runtime_collection.update_one(run_query, {'$set': {"start": None, "status": status}})


def update_rdw_game(run_id, game_name, status, time):
    run_query = {"_id": run_id, "game_data.name": game_name}
    current_game = next(game for game in fetch_rdw_run(run_id)["game_data"] if game["name"] == game_name)
    updated = False  # variable returned to view, verifies if update condition went through

    if status == "IN-PROGRESS":
        if current_game["status"] in ["PENDING"]:
            runtime_collection.update_one(run_query, {'$set': {"game_data.$.start": time, "game_data.$.status": status}})
            updated = True
    elif status == "COMPLETE":
        if current_game["status"] in ["IN-PROGRESS"]:
            runtime_collection.update_one(run_query, {'$set': {"game_data.$.end": time, "game_data.$.status": status}})
            updated = True
    elif status == "CANCELED":
        # do something else, maybe reset to pending?
        if current_game["status"] in ["IN-PROGRESS"]:
            runtime_collection.update_one(run_query, {'$set': {"game_data.$.start": None, "game_data.$.status": "PENDING"}})
            updated = True
    return updated, current_game["status"]


def check_if_run_complete(run_id, time):
    run_attributes = fetch_rdw_run(run_id)
    is_complete = all([game["status"] == "COMPLETE" for game in run_attributes["game_data"]])
    already_complete = run_attributes["status"] == "COMPLETE"
    total_time_for_run = "IN-PROGRESS"
    if already_complete:
        return already_complete, run_attributes["end"]
    if is_complete:
        total_time_for_run = time - run_attributes["start"]
        total_in_game_time = calculate_in_game_time(run_attributes["game_data"])
        update_rdw_run(run_id, "COMPLETE", time, (format_time_delta(total_time_for_run), format_time_delta(total_in_game_time)))
    return is_complete, total_time_for_run


def get_user_coins(user_id):
    user = user_collection.find_one({"_id": user_id})
    if user is None:
        return 500
    return user.get("coins", 500)


def update_user_coins(user_id, delta):
    user_query = {"_id": user_id}
    user = user_collection.find_one(user_query)
    if user is None:
        current_coins = 500
    else:
        current_coins = user.get("coins", 500)
    new_coins = max(current_coins + delta, 0)
    user_collection.update_one(user_query, {'$set': {'coins': new_coins}}, upsert=True)
    return new_coins


def create_bet(creator_id, creator_name, channel_id, description, outcomes):
    new_bet = {
        "creator_id": creator_id,
        "creator_name": creator_name,
        "channel_id": channel_id,
        "message_id": None,
        "description": description,
        "outcomes": outcomes,
        "status": "OPEN",
        "bets": [],
        "winner_outcome": None,
        "created_at": datetime.now()
    }
    response = bets_collection.insert_one(new_bet)
    new_bet["_id"] = response.inserted_id
    return new_bet


def fetch_bet(bet_id):
    from bson.objectid import ObjectId
    return bets_collection.find_one({"_id": ObjectId(bet_id)})


def fetch_open_bets():
    return bets_collection.find({"status": "OPEN"})


def add_wager_to_bet(bet_id, user_id, username, outcome, amount):
    from bson.objectid import ObjectId
    bet_query = {"_id": ObjectId(bet_id)}
    wager = {"user_id": user_id, "username": username, "outcome": outcome, "amount": amount}
    bets_collection.update_one(bet_query, {'$push': {'bets': wager}})


def update_user_wager(bet_id, user_id, amount):
    from bson.objectid import ObjectId
    bet_query = {"_id": ObjectId(bet_id), "bets.user_id": user_id}
    bets_collection.update_one(bet_query, {'$inc': {'bets.$.amount': amount}})


def update_bet_message_id(bet_id, message_id):
    from bson.objectid import ObjectId
    bet_query = {"_id": ObjectId(bet_id)}
    bets_collection.update_one(bet_query, {'$set': {'message_id': message_id}})


def award_rdw_completion_coins(run_id):
    from formatting import calculate_rdw_reward
    run = fetch_rdw_run(run_id)
    if not run or run["status"] != "COMPLETE":
        return

    reward = calculate_rdw_reward(run["end"] - run["start"])
    for user in run["users"]:
        update_user_coins(user["id"], reward)


def user_has_bet(bet_id, user_id):
    from bson.objectid import ObjectId
    bet = bets_collection.find_one({"_id": ObjectId(bet_id)})
    if not bet:
        return None
    for wager in bet.get("bets", []):
        if wager["user_id"] == user_id:
            return wager["outcome"]
    return None


def settle_bet(bet_id, winner_outcome):
    from bson.objectid import ObjectId
    bet_query = {"_id": ObjectId(bet_id)}
    bets_collection.update_one(bet_query, {'$set': {'status': 'SETTLED', 'winner_outcome': winner_outcome}})
    return bets_collection.find_one(bet_query)


def close_bet(bet_id):
    from bson.objectid import ObjectId
    bet_query = {"_id": ObjectId(bet_id)}
    bets_collection.update_one(bet_query, {'$set': {'status': 'CLOSED'}})
    return bets_collection.find_one(bet_query)
