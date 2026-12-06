"""Bounded lexical C evidence extraction, not a preprocessor or control-flow proof."""
import re

LITERALS=re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',re.S)
HEAD=re.compile(r'(?m)^[ \t]*(?:(?:static|inline|extern|const|volatile|unsigned|signed|long|short)\s+)*(?:struct\s+\w+|enum\s+\w+|\w+)[ \t]+(?:\*+[ \t]*)?(\w+)\s*\(')


def mask(text):
    if not isinstance(text,str) or len(text)>2*1024**2:raise ValueError('bounded C source text required')
    return LITERALS.sub(lambda m:''.join('\n' if c=='\n' else ' ' for c in m[0]),text)


def closing(text,start,left='(',right=')'):
    if text[start]!=left:raise ValueError('opening delimiter required')
    depth=0
    for i in range(start,len(text)):
        if text[i]==left:depth+=1
        elif text[i]==right:
            depth-=1
            if not depth:return i
    raise ValueError('unbalanced C source delimiters')


def functions(text):
    plain=mask(text);out=[]
    for match in HEAD.finditer(plain):
        end=closing(plain,plain.index('(',match.start()))+1
        while end<len(plain) and plain[end].isspace():end+=1
        if end>=len(plain) or plain[end]!='{':continue
        stop=closing(plain,end,'{','}')+1
        out.append({'name':match[1],'start':match.start(),'end':stop,
                    'line':text.count('\n',0,match.start())+1,'last_line':text.count('\n',0,stop)+1})
    return out


def arguments(plain,start):
    stop=closing(plain,start);stack=[];parts=[];previous=start+1
    for i in range(start+1,stop):
        char=plain[i]
        if char in '([{':stack.append(char)
        elif char in ')]}':
            if not stack:raise ValueError('unbalanced argument expression')
            stack.pop()
        elif char==',' and not stack:parts.append((previous,i));previous=i+1
    parts.append((previous,stop))
    return parts,stop


def calls(text,pattern):
    plain=mask(text);owners=functions(text);out=[]
    for match in re.finditer(r'\b('+pattern+r')\s*\(',plain):
        start=plain.index('(',match.start());parts,stop=arguments(plain,start)
        # Declarations and definitions are not call sites. Only report bodies.
        owner=next((f for f in owners if f['start']<match.start()<f['end']),None)
        if owner is None or owner['name']==match[1] and match.start()<plain.index('{',owner['start']):continue
        out.append({'api':match[1],'function':owner['name'],'line':text.count('\n',0,match.start())+1,
                    'last_line':text.count('\n',0,stop)+1,'arguments':[' '.join(plain[a:b].split()) for a,b in parts],
                    'start':match.start(),'end':stop+1})
    return out
