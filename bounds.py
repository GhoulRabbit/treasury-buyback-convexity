"""Small outward-rounded interval type for the certificates. No rates are binary inputs."""
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache

Q = 10**30

@lru_cache(None)
def exp_point(a):
    # a/Q is exact in this context. Decimal.exp is correctly rounded to
    # 80 significant digits. One grid unit covers truncation and rounding.
    assert -10**6*Q < a < 5*Q
    with localcontext() as ctx:
        ctx.prec = 80
        return int((Decimal(a)/Q).exp()*Q)

class I:
    __slots__ = ('a','b')
    def __init__(self, a, b):
        assert type(a)==type(b)==int and a<=b
        self.a,self.b=a,b
    @property
    def lower(self):
        return I(self.a,self.a)
    @property
    def upper(self):
        return I(self.b,self.b)
    def __add__(self,other):
        o=num(other)
        return I(self.a+o.a,self.b+o.b)
    __radd__=__add__
    def __neg__(self):
        return I(-self.b,-self.a)
    def __sub__(self,o):
        return self+(-num(o))
    def __rsub__(self,o):
        return num(o)+(-self)
    def __mul__(self,o):
        if type(o)==int:
            return I(self.a*o,self.b*o) if o>=0 else (-self)*(-o)
        o=num(o)
        k=(self.a*o.a,self.a*o.b,self.b*o.a,self.b*o.b)
        return I(min(k)//Q,-((-max(k))//Q))
    __rmul__=__mul__
    def __truediv__(self,o):
        o=num(o)
        if o.b<0: return (-self)/(-o)
        if o.a<=0: raise ZeroDivisionError(o)
        u=self.a*Q
        v=self.b*Q
        return I(u//(o.b if u>=0 else o.a),-((-v)//(o.a if v>=0 else o.b)))
    def __rtruediv__(self,o):
        return num(o)/self
    def exp(self):
        return I(max(0,exp_point(self.a)-1),exp_point(self.b)+1)
    def __float__(self):
        # For searching and reporting only.
        return (self.a+self.b)/(2*Q)
    def __repr__(self):
        return 'I(%d,%d)'%(self.a,self.b)
    def __format__(self,fmt):
        return format(float(self),fmt)

@lru_cache(None)
def fixed(x):
    if type(x)==int: return I(x*Q,x*Q)
    assert type(x) in (str,Fraction)
    v=Fraction(x)*Q
    return I(v.numerator//v.denominator,-((-v.numerator)//v.denominator))

def num(x):
    return x if isinstance(x,I) else fixed(x)

def floor_min(seq):
    a=min(x.a for x in seq)
    return I(a,a)

def ceil_max(seq):
    a=max(x.b for x in seq)
    return I(a,a)

def down(x,n=8):
    v=x.a*10**n//Q
    return ('-' if v<0 else '')+str(abs(v)//(10**n))+'.'+str(abs(v)%10**n).zfill(n)

def up(x,n=8):
    v=-((-x.b)*10**n//Q)
    return ('-' if v<0 else '')+str(abs(v)//(10**n))+'.'+str(abs(v)%10**n).zfill(n)