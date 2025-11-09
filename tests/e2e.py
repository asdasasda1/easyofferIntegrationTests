import os

import pytest

from playwright.sync_api import Page, expect
from mentor.models import Profession

os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_login_and_open_analytics(live_server, page: Page):
    username = "testuser"
    page.goto(f"{live_server.url}/mentor", wait_until="domcontentloaded")

    page.click('a[href="/users/register/"]')
    page.fill('input[name="email"]', "testuser@example.com")
    page.fill('input[name="username"]', username)
    page.fill('input[name="password1"]', "Testpass123!")
    page.fill('input[name="password2"]', "Testpass123!")
    page.click('button[type="submit"]')

    expect(page.locator("h1")).to_contain_text("Личный кабинет", timeout=10000)


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_add_mock_interview(page: Page, live_server):
    # 1. Создаём профессию в тестовой БД
    profession = Profession.objects.create(
        title="Java Developer",
        slug="java-dev",
        public_rating=True,
        public_mock=True,
        public_analytic=True,
        public_mentor=True,
        description="Test profession",
        telegram_chat="",
        votes=0,
        votes_access=0
    )

    page.goto(f"{live_server.url}/mock", wait_until="domcontentloaded")

    page.click('a[data-bs-target="#exampleModal"]')

    title = "Собеседование Java Junior | Подготовка к реальному собеседованию | Jetbulb"
    youtube_url = "https://www.youtube.com/watch?v=lg-1zrIcREA&t=2149s"

    modal = page.locator('#exampleModal')

    modal.locator('input[name="title"]').fill(title)
    modal.locator('input[name="url"]').fill(youtube_url)
    modal.locator('select[name="profession"]').select_option(value=str(profession.id))
    modal.locator('select[name="grade"]').select_option(value="Junior")

    modal.locator('div.modal-footer button[type="submit"]').click()

    page.goto(f"{live_server.url}/mock", wait_until="domcontentloaded")
    row = page.locator('table tbody tr', has_text=title)
    expect(row).to_be_visible(timeout=10000)

    link = row.locator('td a')
    expect(link).to_have_attribute('href', youtube_url)
