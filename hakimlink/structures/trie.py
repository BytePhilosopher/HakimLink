
class TrieNode:
    def __init__(self):
        self.children = {}
        self.licenses = set()


class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word, license):
        current = self.root
        word = word.lower()

        for char in word:
            if char not in current.children:
                current.children[char] = TrieNode()

            current = current.children[char]

        current.licenses.add(license)

    def search_exact(self, word):
        """Return the licenses stored under an exact word.

        The lookup is case-insensitive. It returns a new empty set when the
        word is missing, and a copy of the stored licenses when it exists.
        """
        current = self.root
        word = word.lower()

        for char in word:
            if char not in current.children:
                return set()

            current = current.children[char]

        return current.licenses.copy()

    def search_prefix(self, prefix, limit=None):
        """Return {word: licenses} for words starting with prefix.

        Matching is case-insensitive. The method returns {} for a missing
        prefix or for a limit of zero or less. If limit is positive, at most
        that many matching words are returned; omitted limit returns all
        matches. The license set for each result is returned as a copy.
        """
        if limit is not None and limit <= 0:
            return {}

        current = self.root
        prefix = prefix.lower()

        for char in prefix:
            if char not in current.children:
                return {}

            current = current.children[char]

        results = {}
        path = list(prefix)
        exhausted = object()

        if current.licenses:
            results[prefix] = current.licenses.copy()
            if limit is not None and len(results) >= limit:
                return results

        stack = [iter(current.children.items())]

        while stack:
            entry = next(stack[-1], exhausted)
            if entry is exhausted:
                stack.pop()
                if stack:
                    path.pop()
                continue
            char, child = entry

            path.append(char)
            if child.licenses:
                results["".join(path)] = child.licenses.copy()
                if limit is not None and len(results) >= limit:
                    break

            if child.children:
                stack.append(iter(child.children.items()))
            else:
                path.pop()

        return results

    def delete(self, word, license):
        word = word.lower()

        def remove(node, depth):
            if depth == len(word):
                if license not in node.licenses:
                    return False, False

                node.licenses.remove(license)

                should_prune = (
                    not node.licenses and not node.children
                )

                return True, should_prune

            char = word[depth]

            if char not in node.children:
                return False, False

            removed, should_prune = remove(
                node.children[char], depth + 1
            )

            if should_prune:
                del node.children[char]

            should_prune = (
                not node.licenses and not node.children
            )

            return removed, should_prune

        removed, _ = remove(self.root, 0)

        return removed
