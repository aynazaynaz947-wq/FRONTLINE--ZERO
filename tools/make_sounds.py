"""Original synthesized sound effects."""
import math, random, struct, wave
def save(name, secs, f):
    with wave.open(f"assets/sfx/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
        n = int(secs*22050)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1,min(1,f(i/22050)*(1-i/n)**2))*12000))
                               for i in range(n)))
random.seed(2)
tone = lambda hz,t: math.sin(2*math.pi*hz*t)
save("shot", .12, lambda t: random.uniform(-1,1)*.7+tone(110,t))
save("boom", .45, lambda t: random.uniform(-1,1)*.5+tone(60,t))
save("click", .06, lambda t: tone(900,t))
save("win", .9, lambda t: tone([392,523,659][min(2,int(t*4))],t))
save("lose", .9, lambda t: tone([330,262,196][min(2,int(t*4))],t))
# 8-second looping military theme: bass, drum and a minor melody
def music(t):
    beat = t*2; k = int(beat); frac = beat-k
    env = 1/max(.05, (1-t/8)**2)  # cancel save()'s fade so the loop is even
    bass = tone([55,55,44,49][int(t/2)%4], t)*.5
    drum = tone(70, t)*math.exp(-frac*14) + (random.uniform(-.3,.3)*math.exp(-frac*25) if k%2 else 0)
    lead = tone([220,262,330,262,175,220,196,247][(k//2)%8], t)*.18*math.exp(-frac*2)
    return (bass*.6+drum*.7+lead)*env*.7
save("music", 8, music)
def loop(name, secs, f):  # cancel save()'s fade so loops stay even
    save(name, secs, lambda t: f(t)/max(.02, (1-t/secs)**2))
low = [0.0]
def wind(t):
    low[0] += (random.uniform(-1,1)-low[0])*.03
    return low[0]*(1.2+.6*math.sin(math.pi*t))
save("step", .09, lambda t: random.uniform(-.5,.5)+tone(85,t)*.5)
loop("wind", 4, wind)
loop("rain", 3, lambda t: random.uniform(-.35,.35))
loop("crickets", 2, lambda t: tone(4200,t)*.25 if (t*3)%1 < .3 and (t*30)%1 < .5 else 0)
loop("engine", 1, lambda t: (tone(48,t)+.5*tone(96,t)+random.uniform(-.2,.2))*.4)
