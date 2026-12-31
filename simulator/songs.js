// Names and lengths of the tracks, in seconds. Only the first one was measured; the others are
// GUESSES until their MP3 is loaded in the page, which uses the real length by itself.
const SONGS = {
  1: { name: 'I Did, original', seconds: 37.56 },
  2: { name: 'I Did, cumbia', seconds: 110, guess: true },
  3: { name: 'I Did, lofi', seconds: 90, guess: true },
  4: { name: 'I Did, metal', seconds: 90, guess: true },
  5: { name: 'For Whom the Bell Tolls', seconds: 60, guess: true },
};

// How long the real MP3 player takes to start sounding after it gets the order. Not measured:
// it is what makes both hits of track 1 (16.78 s and 24.60 s) land on their lamp changes.
const PLAYER_DELAY = 0.3;
