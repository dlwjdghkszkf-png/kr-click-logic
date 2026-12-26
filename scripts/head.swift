// 사람·고양이·개 얼굴 자리. 출력 = 파일<TAB>x,y,w,h (0~1, 왼쪽 위 기준). 없으면 빈칸
import Vision
import AppKit
for p in CommandLine.arguments.dropFirst() {
  guard let i = NSImage(contentsOfFile: p), let c = i.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("\(p)\t"); continue }
  let h = VNImageRequestHandler(cgImage: c), f = VNDetectFaceRectanglesRequest(), b = VNDetectAnimalBodyPoseRequest()
  try? h.perform([f, b]); var r: CGRect? = f.results?.max { $0.boundingBox.width < $1.boundingBox.width }?.boundingBox
  if r == nil, let o = b.results?.first, let k = try? o.recognizedPoints(.head) {
    let q = k.values.filter { $0.confidence > 0.2 }.map { $0.location }
    if q.count >= 3 { let x = q.map { $0.x }, y = q.map { $0.y }; r = CGRect(x: x.min()!, y: y.min()!, width: x.max()! - x.min()!, height: y.max()! - y.min()!) }
  }
  if let r = r { print("\(p)\t\(r.minX),\(1 - r.maxY),\(r.width),\(r.height)") } else { print("\(p)\t") }
}
