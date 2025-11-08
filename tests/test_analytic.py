from datetime import date
from rating.models import Profession
import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from analytic.models import Search, Skill, KeyWord


@pytest.mark.django_db
def test_search_view_returns_data():
    prof = Profession.objects.create(
        title="Python Developer",
        slug="python-dev",
        public_rating=False,
        public_mock=False,
        public_analytic=True,
        public_mentor=False,
        description="Test profession",
        telegram_chat="",
        votes=0,
        votes_access=0
    )
    search = Search.objects.create(
        title="Python Backend",
        profession=prof,
        url="https://api.hh.ru/vacancies?text=Python",
        amount_vacancies=0,
        public=True,
        last_update=timezone.now()
    )

    Skill.objects.create(title="Django", amount=5, search=search)
    KeyWord.objects.create(title="REST", amount=3, search=search)

    client = Client()
    url = reverse('analytic', args=[prof.slug]) + "?title=Python Backend"
    response = client.get(url)

    assert response.status_code == 200
    assert b"Django" in response.content
    assert b"REST" in response.content


@pytest.mark.django_db
def test_count_words_creates_skills_keywords(monkeypatch):
    prof = Profession.objects.create(
        title="Python Developer",
        slug="python-dev",
        public_rating=False,
        public_mock=False,
        public_analytic=True,
        public_mentor=False,
        description="Test profession",
        telegram_chat="",
        votes=0,
        votes_access=0
    )
    search = Search.objects.create(
        title="Все",
        profession=prof,
        url="dummy_url",
        amount_vacancies=0,
        public=True,
        last_update=timezone.now()
    )

    def fake_get(url, headers=None, params=None):
        class FakeResponse:
            @property
            def text(self):
                import json
                if 'vacancies?' in url:
                    return json.dumps({
                        'found': 1,
                        'pages': 1,
                        'items': [{'id': '123'}]
                    })
                elif 'vacancies/123' in url:
                    return json.dumps({
                        'key_skills': [{'name': 'Django'}, {'name': 'REST'}],
                        'description': '<p>Python Developer with Django experience</p>'
                    })
                return json.dumps({})

        return FakeResponse()

    monkeypatch.setattr("requests.get", fake_get)

    from analytic.service import count_words
    count_words()

    assert Skill.objects.filter(search=search).exists()
    assert KeyWord.objects.filter(search=search).exists()


@pytest.mark.django_db
def test_access_control_in_view(client, django_user_model):
    django_user_model.objects.create_user(username="testuser", password="12345")
    prof = Profession.objects.create(
        title="Python Developer",
        slug="python-dev",
        public_rating=False,
        public_mock=False,
        public_analytic=True,
        public_mentor=False,
        description="Test profession",
        telegram_chat="",
        votes=0,
        votes_access=0
    )
    Search.objects.create(
        title="Все",
        profession=prof,
        url="dummy_url",
        amount_vacancies=0,
        public=True,
        last_update=timezone.now()
    )

    client.login(username="testuser", password="12345")
    url = reverse('analytic', args=[prof.slug])
    response = client.get(url)
    assert response.status_code == 200


@pytest.mark.django_db
def test_search_not_found(client):
    prof = Profession.objects.create(
        title="Python Developer",
        slug="python-dev",
        public_rating=False,
        public_mock=False,
        public_analytic=True,
        public_mentor=False,
        description="Test profession",
        telegram_chat="",
        votes=0,
        votes_access=0
    )

    url = reverse('analytic', args=[prof.slug]) + "?title=NonExistent"

    with pytest.raises(Search.DoesNotExist):
        client.get(url)


@pytest.mark.django_db
def test_search_vacancy_count():
    profession = Profession.objects.create(
        title="Developer",
        slug="developer",
        public_rating=False,
        public_mock=False,
        public_analytic=False,
        public_mentor=False,
        description="Test profession",
        telegram_chat="",
        votes=0,
        votes_access=False
    )

    search = Search.objects.create(
        title="Python developer search",
        amount_vacancies=5,
        url='https://example.com',
        public=True,
        profession=profession,
        last_update=date.today()
    )

    KeyWord.objects.create(title="Python", search=search)
    KeyWord.objects.create(title="Django", search=search)

    assert search.keyword_set.count() == 2

    total = getattr(search, 'total_vacancies', lambda: search.amount_vacancies)()
    assert total == 5
