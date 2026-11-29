from django.core.cache import cache
from django.db.models import Count, Q, QuerySet
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from apps.blog.mixins import SerializerValidationMixin
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.permissions import PostPermission
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email

CACHE_TIMEOUT = 60 * 10
CATEGORIES_CACHE_KEY = "categories"
TAGS_CACHE_KEY = "tags"


class CategoryViewSet(ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        data = cache.get(CATEGORIES_CACHE_KEY)
        if data is None:
            categories = Category.objects.order_by("name")
            data = CategorySerializer(categories, many=True).data
            cache.set(CATEGORIES_CACHE_KEY, data, CACHE_TIMEOUT)
        return Response(data)


class TagViewSet(ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        data = cache.get(TAGS_CACHE_KEY)
        if data is None:
            tags = Tag.objects.order_by("name")
            data = TagSerializer(tags, many=True).data
            cache.set(TAGS_CACHE_KEY, data, CACHE_TIMEOUT)
        return Response(data)


POSTS_PAGE_SIZE = 10


class PostPagination(PageNumberPagination):
    page_size = POSTS_PAGE_SIZE


class PostViewSet(SerializerValidationMixin, ViewSet):
    permission_classes = [PostPermission]

    def get_queryset(self) -> QuerySet:
        return (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments"))
        )

    def get_post(self, request: Request, pk: str) -> Post:
        if not pk.isascii() or not pk.isdecimal():
            raise NotFound()

        condition = Q(status=Post.Status.PUBLISHED)

        if request.user.is_authenticated:
            condition |= Q(author=request.user)

        return get_object_or_404(
            self.get_queryset().filter(condition),
            pk=pk,
        )

    def list(self, request: Request) -> Response:
        posts = (
            self.get_queryset()
            .filter(status=Post.Status.PUBLISHED)
            .order_by("-created_at", "-id")
        )

        category = request.query_params.get("category")

        if category:
            posts = posts.filter(category__slug=category)

        paginator = PostPagination()
        page = paginator.paginate_queryset(posts, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def retrieve(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk)
        return Response(PostDetailSerializer(post).data)

    def create(self, request: Request) -> Response:
        serializer = PostWriteSerializer(data=request.data)
        self.validate_serializer(serializer)

        max_length = Post._meta.get_field("slug").max_length
        base = slugify(serializer.validated_data["title"]) or "post"
        slug = base[:max_length]
        number = 2

        while Post.objects.filter(slug=slug).exists():
            suffix = f"-{number}"
            slug = base[: max_length - len(suffix)] + suffix
            number += 1

        post = serializer.save(author=request.user, slug=slug)
        post = self.get_queryset().get(pk=post.pk)

        return Response(
            PostDetailSerializer(post).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk)
        self.check_object_permissions(request, post)

        serializer = PostWriteSerializer(post, data=request.data, partial=True)

        self.validate_serializer(serializer)
        serializer.save()

        post = self.get_queryset().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data)

    def destroy(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk)
        self.check_object_permissions(request, post)
        post.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="comments",
        permission_classes=[IsAuthenticatedOrReadOnly],
    )
    def comments(self, request: Request, pk: str) -> Response:
        post = self.get_post(request, pk)

        if post.status != Post.Status.PUBLISHED:
            raise NotFound()

        if request.method == "GET":
            comments = (
                Comment.objects.filter(post=post)
                .select_related("author")
                .order_by("created_at", "id")
            )

            return Response(CommentSerializer(comments, many=True).data)

        serializer = CommentSerializer(data=request.data)
        self.validate_serializer(serializer)
        comment = serializer.save(post=post, author=request.user)
        send_new_comment_email.delay(comment.id)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )
