from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from cinema.models import Actor, Genre, Movie


class MovieRelationsTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.drama = Genre.objects.create(name="Drama")
        self.crime = Genre.objects.create(name="Crime")
        self.actor = Actor.objects.create(first_name="Al", last_name="Pacino")
        self.other_actor = Actor.objects.create(
            first_name="Robert", last_name="De Niro"
        )
        self.movie = Movie.objects.create(
            title="Heat", description="Heat description", duration=170
        )
        self.movie.actors.add(self.actor)
        self.movie.genres.add(self.drama)

    def test_movie_shows_ids_of_actors_and_genres(self) -> None:
        response = self.client.get(f"/api/cinema/movies/{self.movie.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["actors"], [self.actor.id])
        self.assertEqual(response.data["genres"], [self.drama.id])

    def test_create_movie_with_actors_and_genres(self) -> None:
        response = self.client.post(
            "/api/cinema/movies/",
            {
                "title": "Irishman",
                "description": "Irishman description",
                "duration": 209,
                "actors": [self.actor.id, self.other_actor.id],
                "genres": [self.crime.id],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        movie = Movie.objects.get(title="Irishman")
        self.assertEqual(
            set(movie.actors.all()), {self.actor, self.other_actor}
        )
        self.assertEqual(list(movie.genres.all()), [self.crime])

    def test_put_replaces_and_patch_keeps_relations(self) -> None:
        url = f"/api/cinema/movies/{self.movie.id}/"
        self.client.put(
            url,
            {
                "title": "Heat",
                "description": "Heat description",
                "duration": 170,
                "actors": [self.other_actor.id],
                "genres": [self.crime.id],
            },
            format="json",
        )
        self.client.patch(url, {"duration": 171}, format="json")

        self.movie.refresh_from_db()
        self.assertEqual(self.movie.duration, 171)
        self.assertEqual(list(self.movie.actors.all()), [self.other_actor])
        self.assertEqual(list(self.movie.genres.all()), [self.crime])

    def test_unknown_actor_is_rejected(self) -> None:
        response = self.client.post(
            "/api/cinema/movies/",
            {
                "title": "Ghost",
                "description": "Ghost description",
                "duration": 100,
                "actors": [999],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("actors", response.data)
        self.assertFalse(Movie.objects.filter(title="Ghost").exists())

    def test_movie_list_uses_constant_number_of_queries(self) -> None:
        for number in range(5):
            movie = Movie.objects.create(
                title=f"Movie {number}", description="Text", duration=90
            )
            movie.actors.add(self.actor, self.other_actor)
            movie.genres.add(self.drama, self.crime)

        with self.assertNumQueries(3):
            response = self.client.get("/api/cinema/movies/")

        self.assertEqual(len(response.data), 6)


class GenreValidationTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.drama = Genre.objects.create(name="Drama")
        self.crime = Genre.objects.create(name="Crime")

    def test_genre_name_must_be_unique(self) -> None:
        created = self.client.post("/api/cinema/genres/", {"name": "Drama"})
        updated = self.client.put(
            f"/api/cinema/genres/{self.crime.id}/", {"name": "Drama"}
        )
        patched = self.client.patch(
            f"/api/cinema/genres/{self.crime.id}/", {"name": "Drama"}
        )

        for response in (created, updated, patched):
            self.assertEqual(
                response.status_code, status.HTTP_400_BAD_REQUEST
            )
            self.assertIn("name", response.data)
        self.assertEqual(Genre.objects.filter(name="Drama").count(), 1)

    def test_genre_put_saves_and_patch_accepts_empty_data(self) -> None:
        url = f"/api/cinema/genres/{self.crime.id}/"

        put = self.client.put(url, {"name": "Thriller"})
        patch = self.client.patch(url, {})

        self.assertEqual(put.status_code, status.HTTP_200_OK)
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        self.crime.refresh_from_db()
        self.assertEqual(self.crime.name, "Thriller")

    def test_put_requires_all_fields_and_patch_does_not(self) -> None:
        url = "/api/cinema/cinema_halls/"
        hall_id = self.client.post(
            url, {"name": "Blue", "rows": 10, "seats_in_row": 12}
        ).data["id"]

        put = self.client.put(f"{url}{hall_id}/", {"name": "Red"})
        patch = self.client.patch(f"{url}{hall_id}/", {"name": "Red"})

        self.assertEqual(put.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(put.data), {"rows", "seats_in_row"})
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        self.assertEqual(patch.data["rows"], 10)
