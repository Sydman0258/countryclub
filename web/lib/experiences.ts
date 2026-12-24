/* Everything a guest can do, in full. SAMPLE DETAILS: replace the times, prices, distances and rules
   with the estate's real ones, then set SAMPLE_DETAILS to false to remove the notice on the page. */
import type { PlateVariant } from "./types";

export const SAMPLE_DETAILS = true;

export type Activity = {
  id: string;
  name: string;
  summary: string;
  effort: 1 | 2 | 3;
  when: string;
  takes: string;
  price: number; // per person; 0 means included in the stay
  where: string;
  happens: string[];
  bring: string;
  know: string;
  ask: string;
};

export type Group = { id: string; label: string; title: string; variant: PlateVariant; seed: number; items: Activity[] };

export const EFFORT = { 1: "Barely move", 2: "A gentle stroll", 3: "Proper exercise" } as const;

export const GROUPS: Group[] = [
  {
    id: "table",
    label: "Food",
    title: "Eat without lifting a finger",
    variant: "dusk",
    seed: 52,
    items: [
      {
        id: "breakfast", name: "Breakfast at your door", effort: 1, when: "Daily, 7:00 to 10:30", takes: "As long as you like", price: 0, where: "Your own porch",
        summary: "A basket with eggs, warm bread, fruit, yoghurt and coffee, left at your villa.",
        happens: ["Pick a time the night before", "We knock once and leave the basket", "Eat in whatever you slept in", "Leave the basket outside when done"],
        bring: "Nothing.", know: "Tell your host about allergies the day before.", ask: "Message your host before 21:00 the previous evening.",
      },
      {
        id: "counter", name: "Chef’s counter dinner", effort: 2, when: "Wednesday to Sunday, 19:00", takes: "About 2.5 hours", price: 95, where: "Clubhouse, 5 minutes on foot",
        summary: "Eight seats facing the kitchen and a set menu from the garden.",
        happens: ["A drink on the terrace at 19:00", "Six courses, explained as they arrive", "Optional wine pairing", "A cart home if you ask"],
        bring: "Smart-casual clothes.", know: "Only eight seats, so ask early.", ask: "Ask your host at least two days ahead.",
      },
      {
        id: "cellar", name: "Wine sent to your villa", effort: 1, when: "Daily, 12:00 to 21:00", takes: "Delivered in 30 minutes", price: 40, where: "Your villa",
        summary: "A bottle from a small producer, chosen for you, with glasses and something to nibble.",
        happens: ["Say red, white or surprise me", "It arrives with glasses", "We collect everything next morning"],
        bring: "Photo ID if asked.", know: "Price is per bottle. Adults of legal drinking age only.", ask: "Message your host any time before 20:30.",
      },
    ],
  },
  {
    id: "spa",
    label: "Spa",
    title: "Lie down and be looked after",
    variant: "mist",
    seed: 33,
    items: [
      {
        id: "pools", name: "Heated pools", effort: 1, when: "Daily, 7:00 to 22:00", takes: "Stay as long as you like", price: 0, where: "Spa, 8 minutes on foot or ask for a cart",
        summary: "Indoor and outdoor heated pools with loungers and towels.",
        happens: ["Walk in and give your villa name", "Take a towel and robe", "Leave your phone in the basket", "Float"],
        bring: "Swimwear.", know: "Children must be with an adult.", ask: "No booking needed.",
      },
      {
        id: "massage", name: "Massage", effort: 1, when: "Daily, 9:00 to 19:00", takes: "50 or 80 minutes", price: 110, where: "Spa treatment rooms facing the meadow",
        summary: "You lie still. Someone else does all the work.",
        happens: ["Arrive 10 minutes early", "Choose your pressure and oil", "Treatment in a quiet room", "Tea afterwards"],
        bring: "Nothing.", know: "Mention injuries or pregnancy when you book.", ask: "Ask your host a day ahead.",
      },
      {
        id: "couples", name: "Couples’ garden suite", effort: 1, when: "Daily, 10:00 to 18:00", takes: "2 hours", price: 180, where: "Spa, private garden",
        summary: "Two treatments side by side and a private garden to yourselves.",
        happens: ["Foot soak together", "50-minute massage for two", "An hour alone in the garden with fruit"],
        bring: "Swimwear for the tub.", know: "Price is per person.", ask: "Ask your host three days ahead.",
      },
    ],
  },
  {
    id: "golf",
    label: "Golf",
    title: "Golf, as hard or easy as you like",
    variant: "noon",
    seed: 14,
    items: [
      {
        id: "round", name: "18 holes with a cart", effort: 2, when: "Daily, first tee 7:00, last tee 15:00", takes: "About 4 hours", price: 85, where: "First tee, a short stroll from most villas",
        summary: "The full course along the old orchard lines. The cart does the walking.",
        happens: ["Collect cart and clubs at the clubhouse", "Play at your own pace", "Drinks cart passes mid-round"],
        bring: "Golf shoes or trainers, a hat.", know: "Club hire may cost extra.", ask: "Ask your host for a tee time.",
      },
      {
        id: "short", name: "Short-game green", effort: 2, when: "Daylight hours", takes: "20 minutes or more", price: 0, where: "Beside the clubhouse",
        summary: "Putt and chip for a bit, then wander off.",
        happens: ["Borrow a putter and balls", "Play until bored"],
        bring: "Nothing.", know: "First come, first served.", ask: "No booking needed.",
      },
      {
        id: "lesson", name: "Lesson with the pro", effort: 2, when: "Tuesday to Sunday, 9:00 to 16:00", takes: "1 hour", price: 70, where: "Practice range",
        summary: "One-to-one help from the head professional, beginners welcome.",
        happens: ["Quick chat about your level", "Warm-up and swing work", "Two or three things to practise"],
        bring: "Comfortable shoes.", know: "Clubs are lent for the lesson.", ask: "Ask your host a day ahead.",
      },
    ],
  },
  {
    id: "trails",
    label: "Outdoors",
    title: "Get some air",
    variant: "dawn",
    seed: 71,
    items: [
      {
        id: "sunrise", name: "Guided sunrise ridge walk", effort: 3, when: "Saturday and Sunday, meet 30 minutes before sunrise", takes: "About 3 hours", price: 35, where: "Meet at the stable",
        summary: "A steady climb to the ridge with a guide and a hot drink at the top.",
        happens: ["Meet the guide with torches", "Uphill for about an hour", "Watch the sun come up with coffee", "Easy walk back"],
        bring: "Walking shoes, a warm layer, water.", know: "Cancelled in storms.", ask: "Ask your host by 18:00 the day before.",
      },
      {
        id: "fishing", name: "Fly-fishing on the creek", effort: 2, when: "Daily, 8:00 to 17:00", takes: "2 to 3 hours", price: 60, where: "Creek, ask for a cart",
        summary: "Mostly standing still beside water. Catching something is optional.",
        happens: ["Collect rod and waders", "Short casting lesson", "Fish, release, repeat"],
        bring: "Sunglasses and socks.", know: "Catch and release only.", ask: "Ask your host a day ahead.",
      },
      {
        id: "bikes", name: "Bikes and e-bikes", effort: 2, when: "Daylight hours", takes: "Up to you", price: 0, where: "Parked at your villa",
        summary: "Take an e-bike and let the motor handle the hills.",
        happens: ["Unhook the bike", "Follow the marked loops", "Leave it back at your villa"],
        bring: "Closed shoes. Helmets are with the bikes.", know: "Stay on marked paths.", ask: "No booking needed.",
      },
    ],
  },
];
