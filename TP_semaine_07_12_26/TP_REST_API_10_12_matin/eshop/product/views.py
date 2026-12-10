from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from .filters import ProductsFilter
from .serializers import ProductSerializer, ReviewSerializer
from .models import Product, Review


@api_view(['GET'])
def get_products(request):
    filterset = ProductsFilter(request.GET, queryset=Product.objects.all().order_by('id'))
    count = filterset.qs.count()

    resPerPage = 1
    paginator = PageNumberPagination()
    paginator.page_size = resPerPage
    queryset = paginator.paginate_queryset(filterset.qs, request)

    serializer = ProductSerializer(queryset, many=True)
    return Response({"count": count, "resPerPage": resPerPage, "products": serializer.data})


@api_view(['GET'])
def get_product(request, pk):
    product = get_object_or_404(Product, id=pk)
    serializer = ProductSerializer(product, many=False)
    return Response({"product": serializer.data})


@api_view(['POST'])
def new_product(request):
    serializer = ProductSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)          # invalid body -> 400 with the errors

    user = request.user if request.user.is_authenticated else None
    product = serializer.save(user=user)
    return Response({"product": ProductSerializer(product).data}, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'PATCH'])
def update_product(request, pk):
    product = get_object_or_404(Product, id=pk)

    partial = request.method == 'PATCH'                 # PUT = all fields, PATCH = only what's sent
    serializer = ProductSerializer(product, data=request.data, partial=partial)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"product": serializer.data})


@api_view(['DELETE'])
def delete_product(request, pk):
    product = get_object_or_404(Product, id=pk)
    product.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def get_reviews(request):
    reviews = Review.objects.all()
    serializer = ReviewSerializer(reviews, many=True)
    return Response({"reviews": serializer.data})


@api_view(['GET'])
def get_review(request, pk):
    review = get_object_or_404(Review, id=pk)
    return Response({"review": ReviewSerializer(review).data})


@api_view(['POST'])
def new_review(request):
    serializer = ReviewSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"review": serializer.data}, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'PATCH'])
def update_review(request, pk):
    review = get_object_or_404(Review, id=pk)
    serializer = ReviewSerializer(review, data=request.data, partial=request.method == 'PATCH')
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"review": serializer.data})


@api_view(['DELETE'])
def delete_review(request, pk):
    review = get_object_or_404(Review, id=pk)
    review.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)