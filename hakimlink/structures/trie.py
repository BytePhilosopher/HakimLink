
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
        current = self.root
        word = word.lower()

        for char in word:
            if char not in current.children:
                return set()

            current = current.children[char]

        return current.licenses.copy()

    def search_prefix(self, prefix):
        current = self.root
        prefix = prefix.lower()

        for char in prefix:
            if char not in current.children:
                return {}

            current = current.children[char]

        results = {}

        def collect(node, word):
            if node.licenses:
                results[word] = node.licenses.copy()

            for char, child in node.children.items():
                collect(child, word + char)

        collect(current, prefix)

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
