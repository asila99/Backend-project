import os
import random
from uuid import uuid4

from locust import HttpUser, SequentialTaskSet, between, task
from locust.exception import StopUser

OTP_CODE = os.getenv("DEFAULT_OTP_CODE")
TEST_MODE = os.getenv("TEST_MODE", "").lower() in {"true", "1", "yes", "on"}

if not TEST_MODE or not OTP_CODE:
    raise SystemExit("Для нагрузочных тестов задайте в .env TEST_MODE=true и DEFAULT_OTP_CODE")

FIRST_NAMES = ["Себастьян", "Сэм", "Хэйли", "Абигейл", "Харви", "Мару", "Эмили", "Пенни"]
LAST_NAMES = ["Стэн", "Альтман", "Уильмас", "Бреслин", "Спектер", "Клим", "Блант", "Паркер"]
WORDS = ["мотоцикл", "скейт", "фотоаппарат", "аметист", "кофе", "робот", "шитье", "книга", "скульптура", "роман"]


def random_text(words_count: int) -> str:
    return " ".join(random.choices(WORDS, k=words_count)).capitalize()


class UserScenario(SequentialTaskSet):
    @task
    def change_name(self):
        self.client.patch(
            "/users/me",
            json={
                "first_name": random.choice(FIRST_NAMES),
                "last_name": random.choice(LAST_NAMES),
            },
        )

    @task
    def publish_post(self):
        self.client.post(
            "/posts",
            json={"title": random_text(3), "text": random_text(random.randint(10, 50))},
        )

    @task
    def read_posts_and_subscribe(self):
        response = self.client.get("/posts")
        if response.status_code != 200:
            return
        author_ids = {post["author"]["id"] for post in response.json()["items"]}
        author_ids.discard(self.user.user_id)
        if author_ids:
            self.client.put(
                f"/users/{random.choice(list(author_ids))}/subscription",
                name="/users/{user_id}/subscription",
            )

    @task
    def read_feed(self):
        self.client.get("/feed")


class BackendUser(HttpUser):
    wait_time = between(1, 3)
    tasks = [UserScenario]

    def on_start(self):
        email = f"loadtest-{uuid4().hex}@example.com"
        self.client.post("/auth/get_otp", json={"email": email})
        response = self.client.post("/auth/validate_otp", json={"email": email, "otp": OTP_CODE})
        if response.status_code != 200:
            raise StopUser()
        self.client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"

        response = self.client.get("/users/me")
        if response.status_code != 200:
            raise StopUser()
        self.user_id = response.json()["id"]
