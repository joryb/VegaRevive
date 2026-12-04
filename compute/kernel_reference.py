"""Small deterministic CPU references; never GPU performance evidence."""
import math


def gemm(a, b):
    if not a or not b or not b[0] or any(len(row) != len(b) for row in a) or any(len(row) != len(b[0]) for row in b):
        raise ValueError('nonempty rectangular compatible matrices required')
    return [[math.fsum(x*y for x,y in zip(row,column)) for column in zip(*b)] for row in a]


def rows(values, operation, eps=1e-5):
    if not values or any(not row or any(not math.isfinite(x) for x in row) for row in values):
        raise ValueError('nonempty finite rows required')
    if not math.isfinite(eps) or eps <= 0:raise ValueError('positive finite epsilon required')
    out=[]
    for row in values:
        if operation == 'softmax':
            exp=[math.exp(x-max(row)) for x in row];out.append([x/math.fsum(exp) for x in exp])
        elif operation == 'rms_norm':
            scale=1/math.sqrt(math.fsum(x*x for x in row)/len(row)+eps);out.append([x*scale for x in row])
        elif operation == 'silu':out.append([x/(1+math.exp(-x)) if x>=0 else x*math.exp(x)/(1+math.exp(x)) for x in row])
        else:raise ValueError('unsupported operation')
    return out


def dequant_i8(weights, scales):
    if not weights or len(weights)!=len(scales) or any(not math.isfinite(s) or s<=0 for s in scales):
        raise ValueError('positive finite per-row scales required')
    if any(type(x) is not int or not -128<=x<=127 for row in weights for x in row):raise ValueError('signed INT8 encoding required')
    return [[x*s for x in row] for row,s in zip(weights,scales)]
