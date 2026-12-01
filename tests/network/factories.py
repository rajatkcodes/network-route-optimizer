from decimal import Decimal

import factory

from network.models import Edge, Node


class NodeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Node

    name = factory.Sequence(lambda n: f"Server{n}")
    name_key = factory.LazyAttribute(lambda node: node.name.casefold())


class EdgeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Edge

    source = factory.SubFactory(NodeFactory)
    destination = factory.SubFactory(NodeFactory)
    latency = Decimal("1.000")
