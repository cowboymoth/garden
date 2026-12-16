import dl, time
d = dl.Dec(); t0, legs = dl.parse_lines(open("b5.txt").read().splitlines())
s = time.time()
for i in range(50): r = d.ev(t0, legs)
print((time.time()-s)/50)
