# Ed25519 minimo (RFC 8032) - assinar aqui, verificar no app
import hashlib
b=256; q=2**255-19; l=2**252+27742317777372353535851937790883648493
def H(m): return hashlib.sha512(m).digest()
def expmod(b_,e,m):
    r=1
    while e>0:
        if e&1: r=r*b_%m
        b_=b_*b_%m; e>>=1
    return r
def inv(x): return expmod(x,q-2,q)
d=-121665*inv(121666)%q; I=expmod(2,(q-1)//4,q)
def xrecover(y):
    xx=(y*y-1)*inv(d*y*y+1); x=expmod(xx,(q+3)//8,q)
    if (x*x-xx)%q!=0: x=x*I%q
    if x%2!=0: x=q-x
    return x
By=4*inv(5)%q; Bx=xrecover(By); B=[Bx%q,By%q]
def edwards(P,Q):
    x1,y1=P; x2,y2=Q; c=d*x1*x2*y1*y2
    return [(x1*y2+x2*y1)*inv(1+c)%q,(y1*y2+x1*x2)*inv(1-c)%q]
def scalarmult(P,e):
    if e==0: return [0,1]
    Q=scalarmult(P,e//2); Q=edwards(Q,Q)
    if e&1: Q=edwards(Q,P)
    return Q
def encodeint(y):
    return bytes((y>>i)&1 for i in range(b))
def encodepoint(P):
    bits=[(P[1]>>i)&1 for i in range(b-1)]+[P[0]&1]
    return bytes(sum(bits[i*8+j]<<j for j in range(8)) for i in range(b//8))
def bit(h,i): return (h[i//8]>>(i%8))&1
def publickey(sk):
    h=H(sk); a=2**(b-2)+sum(2**i*bit(h,i) for i in range(3,b-2))
    return encodepoint(scalarmult(B,a))
def Hint(m):
    h=H(m); return sum(2**i*bit(h,i) for i in range(2*b))
def signature(m,sk,pk):
    h=H(sk); a=2**(b-2)+sum(2**i*bit(h,i) for i in range(3,b-2))
    r=Hint(h[b//8:b//4]+m); R=scalarmult(B,r)
    S=(r+Hint(encodepoint(R)+pk+m)*a)%l
    return encodepoint(R)+bytes(sum(((S>> (i*8+j))&1)<<j for j in range(8)) for i in range(b//8))
def isoncurve(P):
    x,y=P; return (-x*x+y*y-1-d*x*x*y*y)%q==0
def decodeint(s): return sum(2**i*bit(s,i) for i in range(0,b))
def decodepoint(s):
    y=sum(2**i*bit(s,i) for i in range(b-1)); x=xrecover(y)
    if x&1!=bit(s,b-1): x=q-x
    P=[x,y]
    assert isoncurve(P)
    return P
def checkvalid(sig,m,pk):
    if len(sig)!=64: return False
    try:
        R=decodepoint(sig[:32]); A=decodepoint(pk)
    except Exception: return False
    S=decodeint(sig[32:])
    if S>=l: return False
    h=Hint(sig[:32]+pk+m)
    return scalarmult(B,S)==edwards(R,scalarmult(A,h))
