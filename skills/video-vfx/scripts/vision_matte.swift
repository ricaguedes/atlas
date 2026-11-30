// uso: vision_matte <entrada.mp4> <pasta_saida> [person|foreground]
// Gera mascaras PNG (cinza) por frame com Apple Vision. macOS 14+ para "foreground".
import Foundation
import AVFoundation
import Vision
import CoreImage
let a = CommandLine.arguments
guard a.count >= 3 else { print("uso: vision_matte in.mp4 outdir [person|foreground]"); exit(1) }
let mode = a.count > 3 ? a[3] : "person"
let outDir = URL(fileURLWithPath: a[2]); try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let track = asset.tracks(withMediaType: .video)[0]
let reader = try! AVAssetReader(asset: asset)
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(out); reader.startReading()
let ctx = CIContext(); let cs = CGColorSpaceCreateDeviceGray()
var i = 0; let t0 = Date()
while let sb = out.copyNextSampleBuffer(), let px = CMSampleBufferGetImageBuffer(sb) {
  let h = VNImageRequestHandler(cvPixelBuffer: px, options: [:])
  var mask: CIImage? = nil
  if mode == "foreground" {
    let r = VNGenerateForegroundInstanceMaskRequest(); try! h.perform([r])
    if let o = r.results?.first, let m = try? o.generateScaledMaskForImage(forInstances: o.allInstances, from: h) { mask = CIImage(cvPixelBuffer: m) }
  } else {
    let r = VNGeneratePersonSegmentationRequest(); r.qualityLevel = .accurate
    r.outputPixelFormat = OSType(0x4C303038); try! h.perform([r])  // 'L008' = 8 bits, 1 canal
    if let m = r.results?.first?.pixelBuffer {
      let ci = CIImage(cvPixelBuffer: m); let src = CIImage(cvPixelBuffer: px)
      mask = ci.transformed(by: CGAffineTransform(scaleX: src.extent.width/ci.extent.width, y: src.extent.height/ci.extent.height))
    }
  }
  if let m = mask { try! ctx.writePNGRepresentation(of: m, to: outDir.appendingPathComponent(String(format: "%05d.png", i)), format: .L8, colorSpace: cs) }
  i += 1
}
print("frames: \(i) em \(String(format: "%.1f", Date().timeIntervalSince(t0)))s")
