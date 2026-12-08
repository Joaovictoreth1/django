from operator import attrgetter
from unittest.mock import patch

from django.db import models
from django.test import SimpleTestCase, TestCase
from django.test.utils import isolate_apps

from .base_tests import BaseOrderWithRespectToTests
from .models import Answer, Dimension, Entity, Post, Question


class OrderWithRespectToBaseTests(BaseOrderWithRespectToTests, TestCase):
    Answer = Answer
    Post = Post
    Question = Question

    def test_order_accessors_with_related_name(self):
        parent = Post.objects.create()
        first = Post.objects.create(parent=parent)
        second = Post.objects.create(parent=parent)
        self.assertSequenceEqual(parent.get_children_order(), [first.pk, second.pk])
        parent.set_children_order([second.pk, first.pk])
        self.assertSequenceEqual(parent.get_post_order(), [second.pk, first.pk])


class OrderWithRespectToTests(SimpleTestCase):
    @isolate_apps()
    def test_subclass_ordering_accessor_shadows_inherited_accessor(self):
        class Parent(models.Model):
            class Meta:
                app_label = "order_with_respect_to"

        class Child(Parent):
            class Meta:
                app_label = "order_with_respect_to"

        with patch("django.db.models.base.method_set_order") as set_order:

            class ParentItem(models.Model):
                parent = models.ForeignKey(Parent, models.CASCADE, related_name="items")

                class Meta:
                    app_label = "order_with_respect_to"
                    order_with_respect_to = "parent"

            class Items(models.Model):
                child = models.ForeignKey(Child, models.CASCADE)

                class Meta:
                    app_label = "order_with_respect_to"
                    order_with_respect_to = "child"

        child = Child(pk=1)
        child.set_items_order([1])
        set_order.assert_called_once_with(child, Items, [1])
        self.assertIs(child.get_items_order().model, Items)
        self.assertIs(Parent(pk=1).get_items_order().model, ParentItem)

    def test_related_name_takes_precedence_over_conflicting_legacy_name(self):
        for alias_first in (True, False):
            with self.subTest(alias_first=alias_first), isolate_apps():

                class Parent(models.Model):
                    class Meta:
                        app_label = "order_with_respect_to"

                def child(name, related_name):
                    return type(
                        name,
                        (models.Model,),
                        {
                            "__module__": __name__,
                            "parent": models.ForeignKey(
                                Parent, models.CASCADE, related_name=related_name
                            ),
                            "Meta": type(
                                "Meta",
                                (),
                                {
                                    "app_label": "order_with_respect_to",
                                    "order_with_respect_to": "parent",
                                },
                            ),
                        },
                    )

                with patch("django.db.models.base.method_set_order") as set_order:
                    if alias_first:
                        aliased = child("Aliased", "other")
                        other = child("Other", "others")
                    else:
                        other = child("Other", "others")
                        aliased = child("Aliased", "other")

                parent = Parent(pk=1)
                parent.set_other_order([1])
                set_order.assert_called_once_with(parent, aliased, [1])
                self.assertIs(parent.get_other_order().model, aliased)
                self.assertIs(parent.get_others_order().model, other)
                self.assertIs(parent.get_aliased_order().model, aliased)

    @isolate_apps()
    def test_order_accessors_for_same_named_related_models(self):
        class Parent(models.Model):
            class Meta:
                app_label = "parents"

        class Child(models.Model):
            parent = models.ForeignKey(Parent, models.CASCADE, related_name="first")

            class Meta:
                app_label = "first"
                order_with_respect_to = "parent"

        first_child = Child

        class Child(models.Model):
            parent = models.ForeignKey(Parent, models.CASCADE, related_name="second")

            class Meta:
                app_label = "second"
                order_with_respect_to = "parent"

        parent = Parent(pk=1)
        self.assertIs(parent.get_first_order().model, first_child)
        self.assertIs(parent.get_second_order().model, Child)

    @isolate_apps("order_with_respect_to")
    def test_duplicate_order_field(self):
        class Bar(models.Model):
            class Meta:
                app_label = "order_with_respect_to"

        class Foo(models.Model):
            bar = models.ForeignKey(Bar, models.CASCADE)
            order = models.OrderWrt()

            class Meta:
                order_with_respect_to = "bar"
                app_label = "order_with_respect_to"

        count = 0
        for field in Foo._meta.local_fields:
            if isinstance(field, models.OrderWrt):
                count += 1

        self.assertEqual(count, 1)


class TestOrderWithRespectToOneToOnePK(TestCase):
    def test_set_order(self):
        e = Entity.objects.create()
        d = Dimension.objects.create(entity=e)
        c1 = d.component_set.create()
        c2 = d.component_set.create()
        d.set_component_order([c1.id, c2.id])
        self.assertQuerySetEqual(
            d.component_set.all(), [c1.id, c2.id], attrgetter("pk")
        )
