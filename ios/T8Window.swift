import CoreGraphics

// Preserve the original Stability type. Each anchor holds just the detections
// from one accepted frame. Rechecking it uses the app's own matching tolerances.
struct T8Window {
  private var anchors: [Stability] = []
  private var history = DiceHistory()

  mutating func update(_ frame: ScanFrame) -> Bool {
    guard frame.clear, frame.spots.count == 5 else {
      anchors.removeAll(keepingCapacity: true)
      history = DiceHistory()
      return false
    }
    // Keep the longest suffix in which the new reading matches every prior frame.
    if let lastMismatch = anchors.lastIndex(where: { previous in
      var probe = previous
      _ = probe.update(frame)
      return probe.count < 2
    }) {
      anchors.removeFirst(lastMismatch + 1)
    }
    var current = Stability()
    _ = current.update(frame)
    anchors.append(current)
    if anchors.count > 5 { anchors.removeFirst() }
    let boxes = frame.spots.map { spot in
      DiceBox(face: Int32(spot.face), x: Float(spot.box.minX), y: Float(spot.box.minY),
              w: Float(spot.box.width), h: Float(spot.box.height), score: spot.quality)
    }
    let steadyTrack = boxes.withUnsafeBufferPointer { buffer in
      dice_history_push(&history, buffer.baseAddress, Int32(buffer.count), frame.dim ? 1 : 0, 1, 5)
    }
    return anchors.count >= (frame.dim ? 5 : 3) || steadyTrack != 0
  }
}
