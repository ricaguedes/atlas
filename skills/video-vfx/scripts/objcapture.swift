// uso: objcapture <pasta_de_fotos> <saida.usdz> [preview|reduced|medium|full|raw] [sequential|unordered]
import Foundation
import RealityKit
let a = CommandLine.arguments
guard a.count >= 3 else { print("uso: objcapture fotos/ saida.usdz [detail] [ordem]"); exit(1) }
guard PhotogrammetrySession.isSupported else { print("Hardware sem suporte a Object Capture"); exit(2) }
let detailMap: [String: PhotogrammetrySession.Request.Detail] = ["preview": .preview, "reduced": .reduced, "medium": .medium, "full": .full, "raw": .raw]
let detail = detailMap[a.count > 3 ? a[3] : "reduced"] ?? .reduced
var cfg = PhotogrammetrySession.Configuration()
cfg.sampleOrdering = (a.count > 4 && a[4] == "unordered") ? .unordered : .sequential   // frames de video = sequential
cfg.featureSensitivity = .normal
let session = try PhotogrammetrySession(input: URL(fileURLWithPath: a[1]), configuration: cfg)
Task {
  do { for try await o in session.outputs {
    switch o {
    case .requestProgress(_, let f): FileHandle.standardError.write("\r\(Int(f*100))%".data(using: .utf8)!)
    case .requestError(_, let e): print("\nerro: \(e)"); exit(3)
    case .processingComplete: print("\nok"); exit(0)
    default: break }
  } } catch { print("erro: \(error)"); exit(4) }
}
try session.process(requests: [.modelFile(url: URL(fileURLWithPath: a[2]), detail: detail)])
RunLoop.main.run()
