var SHOW_MAX = 30;
var BODY_COLORS = [
  ["#8e44ad", "#5b2c6f"], ["#c0392b", "#7b241c"], ["#2471a3", "#154360"],
  ["#148f77", "#0b5345"], ["#ca6f1e", "#7e5109"], ["#b03a76", "#6c2148"]
];

function bodySvg(c) {
  return '<svg class="fig" viewBox="0 0 100 64">' +
    '<path d="M4 64 C4 30 24 18 50 18 C76 18 96 30 96 64 Z" fill="' + c[0] + '" stroke="#f1c40f" stroke-width="2.5"/>' +
    '<path d="M36 18 L50 42 L64 18 Z" fill="#f9e79f"/>' +
    '<path d="M43 18 L50 31 L57 18 Z" fill="' + c[1] + '"/>' +
    '<ellipse cx="50" cy="52" rx="14" ry="7" fill="#f5cba7"/>' +
    '<path d="M4 64 C20 56 80 56 96 64" fill="none" stroke="' + c[1] + '" stroke-width="4"/>' +
    '</svg>';
}

showQueue = function (m) {
  var items = m.items || [];
  qrow.innerHTML = "";
  if (!items.length) {
    qbox.style.display = "none";
    return;
  }
  qbox.style.display = "block"; qbox.className = items.length > 12 ? "compact" : "";
  qcount.textContent = items.length + " người chờ";
  items.slice(0, SHOW_MAX).forEach(function (it, idx) {
    var q = document.createElement("div");
    q.className = "q";

    var num = document.createElement("span");
    num.className = "q-num";
    num.textContent = "#" + (idx + 1);
    q.appendChild(num);

    if (it.kind === "phongthuy") {
      var star = document.createElement("span");
      star.className = "q-star";
      star.textContent = "★";
      q.appendChild(star);
    }

    var img = document.createElement("img");
    img.className = "head";
    setHead(img, it.avatar);
    q.appendChild(img);

    var fig = document.createElement("div");
    fig.className = "figwrap";
    fig.innerHTML = bodySvg(BODY_COLORS[idx % BODY_COLORS.length]);
    q.appendChild(fig);

    var lb = document.createElement("div");
    lb.className = "label";
    lb.textContent = it.nick;
    q.appendChild(lb);

    qrow.appendChild(q);
  });
  if (items.length > SHOW_MAX) {
    var more = document.createElement("div");
    more.className = "more";
    more.textContent = "+" + (items.length - SHOW_MAX) + " người nữa";
    qrow.appendChild(more);
  }
};

var bubble = document.createElement("div");
bubble.id = "bubble";
bubble.style.display = "none";
stage.appendChild(bubble);

function say(m) {
  bubble.textContent = m.text;
  bubble.style.display = "block";
  if (m.audio) {
    player.src = m.audio;
    player.play().catch(function () { unlock.style.display = "block"; });
  }
}

function unsay() {
  bubble.style.display = "none";
  player.pause();
}
