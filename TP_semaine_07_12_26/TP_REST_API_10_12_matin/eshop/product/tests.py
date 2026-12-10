from rest_framework import status
from rest_framework.test import APITestCase

from .models import Product, Review


class ReviewCRUDTests(APITestCase):

    def setUp(self):
        # Exécuté avant chaque test : on prépare un produit et un avis
        self.product = Product.objects.create(
            name="iphone", description="telephone", price=650,
            brand="Apple", category="Electronics", stock=5,
        )
        self.review = Review.objects.create(
            product=self.product, name="Marietou", rating=5, comment="Super iphone",
        )

    #CREATE 
    def test_create_review(self):
        data = {"product": self.product.id, "name": "Paul", "rating": 4, "comment": "Bien"}
        response = self.client.post('/api/reviews/new/', data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 2)

    def test_create_review_invalid_product(self):
        data = {"product": 999, "name": "Paul", "rating": 4, "comment": "Bien"}
        response = self.client.post('/api/reviews/new/', data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    #READ 
    def test_list_reviews(self):
        response = self.client.get('/api/reviews/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["reviews"]), 1)

    def test_get_one_review(self):
        response = self.client.get(f'/api/reviews/{self.review.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["review"]["comment"], "Super iphone")

    def test_get_review_not_found(self):
        response = self.client.get('/api/reviews/999/')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    #UPDATE
    def test_update_review_patch(self):
        response = self.client.patch(f'/api/reviews/{self.review.id}/update/', {"rating": 3}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 3)

    def test_update_review_put(self):
        data = {"product": self.product.id, "name": "Marietou", "rating": 2, "comment": "Trop cher"}
        response = self.client.put(f'/api/reviews/{self.review.id}/update/', data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.review.refresh_from_db()
        self.assertEqual(self.review.comment, "Trop cher")

    #DELETE
    def test_delete_review(self):
        response = self.client.delete(f'/api/reviews/{self.review.id}/delete/')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Review.objects.count(), 0)