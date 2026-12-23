// Trip dates as the Android date picker announces them, e.g. "January 5, 2027".
const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December'];

function label(daysFromNow) {
  const d = new Date();
  d.setDate(d.getDate() + daysFromNow);
  return months[d.getMonth()] + ' ' + d.getDate() + ', ' + d.getFullYear();
}

output.start = label(1);
output.end = label(2);
