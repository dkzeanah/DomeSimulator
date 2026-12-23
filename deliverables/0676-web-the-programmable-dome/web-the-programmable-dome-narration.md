# The Programmable Dome - Voiceover Script

The timestamps match the deterministic ModernGL video export.
Read conversationally; the on-screen equations carry the dense numbers.

## 01. The missing triangle

Time: 00:00:00.000 - 00:00:37.000

If 40 triangles could talk, could you hear one go quiet?

The dynamic house. The programmable house. The mechanical house. The smart home of smart homes. It starts with one idea. I'd give every panel in this dome a little board to report its temperature. Watch the blue lights check in. Now one goes dark. Is that patch of the roof cold? I can't tell. The last reading could be hours old. I want the house to show me exactly where the data stopped. Here's the design I'd like to test.

On-screen math:

- Model   40 triangular panels
- Owner   12 floor sectors
- Owner   3 bands per sector
- US emergency number   911

## 02. One shared wire pair

Time: 00:00:37.000 - 00:01:10.154

The boards would share a controller area network, or CAN bus.

Imagine a panel sending a temperature report. Other boards on that bus can hear the same message. The identifier tells them what kind of report it is. I'd put the location in the data, so the display knows which triangle to light. If a report stops arriving, the display marks the reading stale. Finding out whether the fault is the sensor, the wiring or the board is still my job.

On-screen math:

- Message ID   temperature report
- Data   panel label + reading
- Missing update   mark stale

## 03. A map underfoot

Time: 00:01:10.154 - 00:01:39.077

Now look straight down at the deck.

I've divided the floor plan into 12 sectors. Follow the lit path from the core through the middle to the outer edge. Repeat that shape all the way around and you get 36 places to check. Say there's a damp patch near the door. The map can point me to the outer section that reported it. I still have to find the leak.

On-screen math:

- Core  /  middle  /  outer
- 12 x 3 = 36 floor sections
- 40 panels + 36 sections
- = 76 locations on the map

## 04. Getting hot? Flood that triangle

Time: 00:01:39.077 - 00:02:21.077

Every triangle has its own water loop, so the house can wet just one.

Say one panel on the sunny side gets too hot, far hotter than the sun could make it. The house opens that one loop and floods it. One triangle takes about 1.4 gallons a minute, so a 120 gallon tank keeps it wet for 87 minutes. Flood all forty at once and that tank is empty in 2.2 minutes. Holding off embers from a wildfire would take about 14 tanks. So the flood buys a wall some time. It is not a sprinkler system, and it never replaces getting out.

On-screen math:

- One triangle   1.4 gal/min
- 120 gal tank   87 min for one
- All 40   empty in 2.2 min
- Embers   about 14 tanks

## 05. Smoke or carbon monoxide

Time: 00:02:21.077 - 00:02:58.077

When the air goes bad, the house turns its air flow around.

Smoke detected. The vents at the top open and the fans pull air up and out. The intake at the rim stays shut, so no outside smoke is drawn in. Carbon monoxide detected. The house exhausts the indoor air hard and pulls fresh air in at the rim. The room holds about 54 cubic metres of air to replace. Either way, the house works on the air while you walk out the door. It never asks you to stay.

On-screen math:

- Smoke   out the top, intake shut
- CO   exhaust out, fresh air in
- Room air   54 m3
- People   outside first

## 06. One house, many programs

Time: 00:02:58.077 - 00:03:33.548

Every situation is a program the house runs on its own skin.

Rainstorm. The outer channel catches rain for the tank, about 6,276 gallons a year off this roof. Humid afternoon. The room-side panels run cool, but stay above the 17.6 degree dew point, so they never sweat. Somebody breaking in. The room fills with fog in about 5 seconds. Water coming up. Bladders around the lowest ring inflate, with enough lift to float the dome and 11 percent to spare.

On-screen math:

- Rain   6,276 gal/yr
- Cool   above 17.6 C dew point
- Intruder fog   5 s
- Flood lift   1.11x the weight

## 07. Rules it can't break

Time: 00:03:33.548 - 00:04:09.054

A programmable house needs rules it refuses to break.

Some commands fight each other. Fog with the fresh-air fans running just blows the fog away, so the house refuses it. Flood the walls while the intake pulls outside air in, and you pull wildfire air straight inside. Refused. Every situation is checked against those rules before a single valve moves. That's the mechanical house, and it isn't simple. Making every cell addressable takes 680 valves. Grouping them by ring takes 82.

On-screen math:

- Fog + fans   refused
- Flood + intake   refused
- Every cell   680 valves
- By ring   82 valves

## 08. Follow the afternoon sun

Time: 00:04:09.054 - 00:04:37.977

Could I cool just the patch above my desk?

I'd start with a mock panel in the shop. Let a lamp warm one corner. Then circulate cool water through a sealed loop behind the panel and log how its temperature changes. Leave the next panel alone for comparison. Does the difference last? Does moisture collect? Until I've run that test, I can't promise a cooler room or a smaller bill.

On-screen math:

- Test   warm a small patch
- Compare   loop on versus off
- Log   temperature and moisture
- Cooling performance   unknown

## 09. When the alarm sounds

Time: 00:04:37.977 - 00:05:04.592

Smoke and carbon monoxide alarms have to work independently of this experiment.

Everything the house does in a fire is extra. The flood and the fans buy time; they don't protect people. If there's a fire or a carbon monoxide alarm sounds, get everyone outside to fresh air immediately. In the United States, call 911 from outside. Stay out until responders clear the building.

On-screen math:

- Use independent alarms
- Get outside immediately
- US   call 911 from outside
- Stay out until cleared

## 10. Where did I leave the saw?

Time: 00:05:04.592 - 00:05:36.592

The first thing I want my workshop to learn is where I put things.

I'd show a camera the saw on the stump, mark it in the picture, and correct the model when it guessed wrong. Then I'd try a fresh view. If the camera lost sight of the saw, I'd want the last confirmed location and the time it saw it. That's the same lesson as the silent panel. What would you want your workshop to remember?

On-screen math:

- Label a tool in a frame
- Check it from a different angle
- Keep the last confirmed sighting

## 11. Join me at Zeanah Lab

Time: 00:05:36.592 - 00:05:54.199

What would you build?

Watch a dome come together in the video lessons. Try your own dimensions in the calculators. Read a sample of my book. See how I use AI in the workshop. Visit Zeanah Lab dot com slash club and open a post for a free bonus.

On-screen math:

