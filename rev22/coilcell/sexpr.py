
import re
def parse(s):
    toks = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', s)
    stack=[[]]
    for t in toks:
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0][0]
def dump(x, ind=0):
    if isinstance(x,str): return x
    if all(isinstance(c,str) for c in x): return '('+' '.join(x)+')'
    parts=[]
    out='('+(x[0] if isinstance(x[0],str) else dump(x[0]))
    for c in x[1:]:
        if isinstance(c,str): out+=' '+c
        else: out+='\n'+'  '*(ind+1)+dump(c,ind+1)
    return out+')'
def find(node, key):
    return [c for c in node if isinstance(c,list) and c and c[0]==key]
def get_symbol(path, name):
    root=parse(open(path).read())
    for s in find(root,'symbol'):
        if s[1].strip('"')==name:
            return s
    raise KeyError(name)
