# TP REST API – CRUD Review

## Fichiers ajoutés / modifiés

- `eshop/product/models.py` : modèle `Review`
- `eshop/product/migrations/0002_review.py` : migration de la table `Review`
- `eshop/product/serializers.py` : `ReviewSerializer`
- `eshop/product/views.py` : vues `get_reviews`, `get_review`, `new_review`, `update_review`, `delete_review`
- `eshop/product/urls.py` : routes `reviews/`
- `eshop/product/tests.py` : tests automatiques du CRUD

## Installation et lancement

```bash
pip install django djangorestframework django-filter
cd eshop
python manage.py migrate
python manage.py runserver 8080
```

L'API est accessible sur http://127.0.0.1:8080/api/

> Le port 8000 étant réservé sur mon poste, j'utilise le port 8080.
