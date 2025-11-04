from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Generator, Generic, Iterable, Iterator, Optional, TypeVar
T = TypeVar('T')

@dataclass
class Node(Generic[T]):
    value: T
    next: Optional['Node[T]'] = None

    def __repr__(self) -> str:
        return f'Node({self.value!r})'

class LinkedList(Generic[T]):

    def __init__(self, values: Optional[Iterable[T]]=None) -> None:
        self._head: Optional[Node[T]] = None
        self._tail: Optional[Node[T]] = None
        self._length: int = 0
        if values:
            for value in values:
                self.append(value)

    def append(self, value: T) -> None:
        node = Node(value)
        if self._head is None:
            self._head = self._tail = node
        else:
            assert self._tail is not None
            self._tail.next = node
            self._tail = node
        self._length += 1

    def find(self, predicate: Callable[[T], bool]) -> Optional[T]:
        current = self._head
        while current is not None:
            if predicate(current.value):
                return current.value
            current = current.next
        return None

    def delete(self, predicate: Callable[[T], bool]) -> bool:
        prev: Optional[Node[T]] = None
        current = self._head
        while current is not None:
            if predicate(current.value):
                if prev is None:
                    self._head = current.next
                else:
                    prev.next = current.next
                if current is self._tail:
                    self._tail = prev
                self._length -= 1
                return True
            prev = current
            current = current.next
        return False

    def __iter__(self) -> Iterator[T]:
        current = self._head
        while current is not None:
            yield current.value
            current = current.next

    def __len__(self) -> int:
        return self._length

    def clear(self) -> None:
        self._head = None
        self._tail = None
        self._length = 0

    def to_list(self) -> list[T]:
        return list(iter(self))

    def __repr__(self) -> str:
        return f'LinkedList(length={self._length})'
