from unicodedata import normalize
from app import config
from itertools import combinations
from collections import defaultdict

def text_units(text):
    
    normalized = normalize(config.UNICODE_FORM, text)
    normalized = normalized.translate(config.PERSIAN_LETTERS).casefold()
    normalized = " ".join(normalized.split())
    
    l=len(normalized)

    size = config.GRAM_SIZE
    
    if l<size:
        return {normalized}

    return {normalized[i : i + size] for i in range(l-size +1)}


def jaccard(s1, s2):
    
    common = len(s1 & s2)
    total = len(s1) + len(s2)-common
    
    return common / total



class UnionFind:
    
    def __init__(self,size):
        
        self.parents = list(range(size))
        self.sizes = [1]*size
        
    def find(self, item):
        
        while(self.parents[item] != item):
            
            self.parents[item]=self.parents[self.parents[item]]
            item = self.parents[item]
            
        return item
    
    def union(self,left, right):
        
        left_root = self.find(left)
        right_root = self.find(right)
          
        if left_root == right_root:
            
              return
          
        if self.sizes[left_root] < self.sizes[right_root]:
            
              left_root, right_root = right_root, left_root 
               
        
        self.parents[right_root] = left_root
        self.sizes[left_root]+= self.sizes[right_root]
            


def find_groups(texts: list[tuple[int, str]], threshold: float) -> list[list[int]]:
    
    ordered_texts = sorted(texts)
    units = [text_units(text) for _, text in ordered_texts]
    
    connections = UnionFind(len(units))

    for l, r in combinations(range(len(units)), 2):
        
        similarity=jaccard(units[l], units[r])
        
        if  similarity >= threshold:
            connections.union(l, r)

    groups = {}

    for index, record in enumerate(ordered_texts):
        
        post_id = record[0]
        root = connections.find(index)

        if root not in groups:
            groups[root] = []

        groups[root].append(post_id)

    return [members for members in groups.values() if len(members) >= config.MIN_GROUP_SIZE]