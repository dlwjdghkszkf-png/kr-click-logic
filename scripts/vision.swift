// 썸네일 실측용 macOS Vision — 이미지마다 한글/영문 글자 줄 상자 + 얼굴 상자를 JSON 한 줄로.
// 좌표 = 왼쪽 위 기준 0~1 (x, y, w, h). 외부 패키지 없음.
// 빌드: swiftc -O vision.swift -o vision     사용: ./vision a.jpg b.png …
// (ss-saas/fast/maxi_vision.swift 와 같은 골격 — 언어만 ko-KR 우선)
import Foundation
import Vision
import AppKit

func box(_ r: CGRect) -> [Double] {
    return [Double(r.origin.x), Double(1 - r.origin.y - r.size.height), Double(r.size.width), Double(r.size.height)].map { ($0 * 10000).rounded() / 10000 }
}

for path in CommandLine.arguments.dropFirst() {
    var out: [String: Any] = ["path": path, "text": [], "faces": []]
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        out["error"] = "read"
        print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
        continue
    }
    let tr = VNRecognizeTextRequest()
    tr.recognitionLanguages = ["ko-KR", "en-US"]
    tr.recognitionLevel = .accurate
    tr.usesLanguageCorrection = false
    tr.minimumTextHeight = 0.02
    let fr = VNDetectFaceRectanglesRequest()
    let h = VNImageRequestHandler(cgImage: cg, options: [:])
    try? h.perform([tr, fr])
    var texts: [[String: Any]] = []
    for o in tr.results ?? [] {
        if let c = o.topCandidates(1).first {
            texts.append(["s": c.string, "conf": Double(c.confidence), "box": box(o.boundingBox)])
        }
    }
    var faces: [[String: Any]] = []
    for f in fr.results ?? [] {
        faces.append(["conf": Double(f.confidence), "box": box(f.boundingBox)])
    }
    out["text"] = texts
    out["faces"] = faces
    out["size"] = [cg.width, cg.height]
    print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
}
