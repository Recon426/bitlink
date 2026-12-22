// Device frames. Each has its own screen box and tappable button hotspots drawn on the image.
// All geometry is in fractions of the image (x, y, radius as fraction of width).
// Actions: prev / next / ok / back / menu / status.
export const FRAMES = {
  classic: { n: 'Classic', desc: 'The original Bitlink shell with the full button dock.' },
  link: {
    n: 'Link Device', src: 'assets/frames/linkdevice.webp', aspect: 0.6000, bg: '#0b0f1d',
    screen: [0.1439, 0.1782, 0.8561, 0.5491],
    hot: [[0.2576, 0.7200, 0.0939, 'prev'], [0.5000, 0.7200, 0.1242, 'ok'], [0.7424, 0.7200, 0.0939, 'next'], [0.3409, 0.8518, 0.0879, 'back'], [0.6591, 0.8518, 0.0879, 'menu'], [0.5000, 0.0945, 0.0879, 'status']],
    tip: 'Arrows choose · the gold Link button selects · BACK and MENU pills · the crest on top shows your partner.',
  },
};
