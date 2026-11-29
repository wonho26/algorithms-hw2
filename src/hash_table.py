"""A string-keyed hash table using separate chaining."""


class _Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, next_node=None):
        self.key = key
        self.value = value
        self.next = next_node


class HashTable:
    """A hash table with Horner hashing and linked-list buckets."""

    def __init__(self, bucket_count=8, fixed_size=False, max_load=0.75):
        if not isinstance(bucket_count, int) or isinstance(bucket_count, bool):
            raise TypeError("bucket_count must be an integer")
        if bucket_count <= 0:
            raise ValueError("bucket_count must be positive")
        if not isinstance(fixed_size, bool):
            raise TypeError("fixed_size must be a boolean")
        if max_load is not None and (
            not isinstance(max_load, (int, float))
            or isinstance(max_load, bool)
        ):
            raise TypeError("max_load must be a number or None")
        if max_load is not None and max_load <= 0:
            raise ValueError("max_load must be positive")

        self._bucket_count = bucket_count
        self._buckets = [None] * bucket_count
        self._size = 0
        self._fixed_size = fixed_size
        self._max_load = max_load
        self.last_comparisons = 0

    @property
    def bucket_count(self):
        return self._bucket_count

    @property
    def fixed_size(self):
        return self._fixed_size

    def __len__(self):
        return self._size

    def iter_buckets(self):
        """Yield each bucket's entries in linked-list traversal order."""
        for head in self._buckets:
            entries = []
            node = head
            while node is not None:
                entries.append((node.key, node.value))
                node = node.next
            yield tuple(entries)

    def _index(self, key):
        value = 0
        for char in key:
            value = (value * 31 + ord(char)) % self._bucket_count
        return value

    @staticmethod
    def _validate_key(key):
        if not isinstance(key, str):
            raise TypeError("key must be a string")

    def insert(self, key, value):
        """Insert or replace a key's value."""
        self._validate_key(key)
        bucket_index = self._index(key)
        node = self._buckets[bucket_index]

        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.next

        self._buckets[bucket_index] = _Node(key, value, self._buckets[bucket_index])
        self._size += 1

        if (
            not self._fixed_size
            and self._max_load is not None
            and self._size / self._bucket_count > self._max_load
        ):
            self._resize(self._bucket_count * 2)

    def get(self, key):
        """Return a value, raising KeyError if the key is absent."""
        self._validate_key(key)
        self.last_comparisons = 0
        node = self._buckets[self._index(key)]

        while node is not None:
            self.last_comparisons += 1
            if node.key == key:
                return node.value
            node = node.next

        raise KeyError(key)

    def _resize(self, bucket_count):
        old_buckets = self._buckets
        self._bucket_count = bucket_count
        self._buckets = [None] * bucket_count

        for head in old_buckets:
            node = head
            while node is not None:
                index = self._index(node.key)
                self._buckets[index] = _Node(
                    node.key,
                    node.value,
                    self._buckets[index],
                )
                node = node.next


class LinearProbingHashTable(HashTable):
    """A hash table that resolves collisions with linear probing."""

    def __init__(self, bucket_count=8, fixed_size=False, max_load=0.75):
        super().__init__(bucket_count, fixed_size, max_load)
        self._buckets = [None] * bucket_count
        self.last_probes = 0
        self.last_probe_path = ()

    def iter_buckets(self):
        """Yield each slot's entry, or an empty tuple for an unused slot."""
        for entry in self._buckets:
            yield () if entry is None else (entry,)

    def insert(self, key, value):
        """Insert or replace a key, growing the table when configured."""
        self._validate_key(key)
        start = self._index(key)

        for offset in range(self._bucket_count):
            index = (start + offset) % self._bucket_count
            entry = self._buckets[index]
            if entry is None:
                self._buckets[index] = (key, value)
                self._size += 1
                if (
                    not self._fixed_size
                    and self._max_load is not None
                    and self._size / self._bucket_count > self._max_load
                ):
                    self._resize(self._bucket_count * 2)
                return
            if entry[0] == key:
                self._buckets[index] = (key, value)
                return

        raise OverflowError("hash table is full")

    def get(self, key):
        """Return a value, raising KeyError if the key is absent."""
        self._validate_key(key)
        self.last_comparisons = 0
        self.last_probes = 0
        path = []
        start = self._index(key)

        for offset in range(self._bucket_count):
            index = (start + offset) % self._bucket_count
            path.append(index)
            self.last_probes += 1
            entry = self._buckets[index]
            if entry is None:
                self.last_probe_path = tuple(path)
                raise KeyError(key)
            self.last_comparisons += 1
            if entry[0] == key:
                self.last_probe_path = tuple(path)
                return entry[1]

        self.last_probe_path = tuple(path)
        raise KeyError(key)

    def _resize(self, bucket_count):
        old_buckets = self._buckets
        self._bucket_count = bucket_count
        self._buckets = [None] * bucket_count
        self._size = 0

        for entry in old_buckets:
            if entry is not None:
                self._insert_without_resize(entry[0], entry[1])

    def _insert_without_resize(self, key, value):
        start = self._index(key)
        for offset in range(self._bucket_count):
            index = (start + offset) % self._bucket_count
            if self._buckets[index] is None:
                self._buckets[index] = (key, value)
                self._size += 1
                return
        raise OverflowError("hash table is full")
