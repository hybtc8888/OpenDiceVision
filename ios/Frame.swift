import CoreGraphics

// Rectangles are fractions of the upright square. The origin is the top-left.
struct Spot {
  var face: Int
  var box: CGRect
  var quality: Float
  var reliable: Bool { quality >= (box.width < 0.115 ? 0.61 : 0.57) }
}

struct ScanFrame {
  var spots: [Spot]
  var dim: Bool
  var adjusting = false
  var rescued = false
  var clear: Bool {
    guard !adjusting, spots.count == 5, !rescued || dim,
      let small = spots.map({ $0.box.width }).min(),
      let big = spots.map({ $0.box.width }).max(), small >= 0.069, small > big * 0.66
    else { return false }
    for (i, a) in spots.enumerated() {
      guard (1...6).contains(a.face), a.box.height > 0, a.reliable,
        a.quality >= (rescued ? 0.63 : dim ? 0.60 : 0),
        CGRect(x: 0, y: 0, width: 1, height: 1).contains(
          a.box.insetBy(dx: -0.18 * a.box.width, dy: -0.18 * a.box.height)
        )
      else { return false }
      for b in spots.dropFirst(i + 1) {
        let dx = (a.box.midX - b.box.midX) / (a.box.width + b.box.width)
        let dy = (a.box.midY - b.box.midY) / (a.box.height + b.box.height)
        if hypot(dx, dy) < 0.365 { return false }
      }
    }
    return true
  }
}

struct Stability {
  var count = 0
  var previous: [Spot] = []
  private var previousDim = false
  mutating func update(_ frame: ScanFrame) -> Bool {
    guard frame.clear else {
      count = 0
      previous = []
      return false
    }
    var old = previous
    let same =
      previousDim == frame.dim
      && frame.spots.allSatisfy { spot in
        guard
          let k = old.firstIndex(where: {
            $0.face == spot.face && abs($0.box.midX - spot.box.midX) < spot.box.width * 0.19
              && abs($0.box.midY - spot.box.midY) < spot.box.height * 0.19
              && abs($0.box.width - spot.box.width) < spot.box.width * 0.22
          })
        else { return false }
        old.remove(at: k)
        return true
      }
    previousDim = frame.dim
    previous = frame.spots
    count = same ? count + 1 : 1
    return count >= (frame.dim ? 5 : 3)
  }
}
