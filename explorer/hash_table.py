class HashTable:
    def __init__(self, capacity: int = 8, hash_fn=None):
        self.capacity = capacity
        self.size = 0
        self.hash_fn = hash_fn
        self.buckets = [[] for _ in range(self.capacity)]

    def _bucket_index(self, key) -> int:
        if self.hash_fn is not None:
            return self.hash_fn(key) % self.capacity

        h = 2166136261
        for c in str(key):
            h = ((h ^ ord(c)) * 16777619) & 0xFFFFFFFF
        return h % self.capacity

    def put(self, key, value) -> None:
        index = self._bucket_index(key)
        bucket = self.buckets[index]

        for entry in bucket:
            if entry[0] == key:
                entry[1] = value
                return

        bucket.append([key, value])
        self.size += 1

        if self.size / self.capacity > 0.75:
            self._resize(self.capacity * 2)

    def get(self, key, default=None):
        index = self._bucket_index(key)
        bucket = self.buckets[index]

        for entry in bucket:
            if entry[0] == key:
                return entry[1]

        return default

    def contains(self, key) -> bool:
        index = self._bucket_index(key)
        bucket = self.buckets[index]

        for entry in bucket:
            if entry[0] == key:
                return True

        return False

    def remove(self, key) -> bool:
        index = self._bucket_index(key)
        bucket = self.buckets[index]

        for i in range(len(bucket)):
            if bucket[i][0] == key:
                bucket.pop(i)
                self.size -= 1
                return True

        return False

    def __len__(self) -> int:
        return self.size

    def _resize(self, new_capacity: int) -> None:
        old_buckets = self.buckets
        self.capacity = new_capacity
        self.buckets = [[] for _ in range(self.capacity)]

        for bucket in old_buckets:
            for entry in bucket:
                index = self._bucket_index(entry[0])
                self.buckets[index].append([entry[0], entry[1]])