// Versão do site de um vídeo: H.264, lado menor de no máximo `lado` px, taxa de bits controlada.
// O áudio é copiado sem recomprimir.
// Uso: swift comprimir_video.swift entrada saida.mp4 [lado=720] [bits_por_segundo=2200000]
import AVFoundation
import Foundation

let args = CommandLine.arguments
guard args.count >= 3 else {
    FileHandle.standardError.write("uso: comprimir_video.swift entrada saida.mp4 [lado] [bits]\n".data(using: .utf8)!)
    exit(2)
}
let entrada = URL(fileURLWithPath: args[1])
let saida = URL(fileURLWithPath: args[2])
let lado = args.count > 3 ? Double(args[3])! : 720
let bits = args.count > 4 ? Int(args[4])! : 2_200_000

func falhar(_ msg: String) -> Never {
    FileHandle.standardError.write((msg + "\n").data(using: .utf8)!)
    exit(1)
}

let asset = AVURLAsset(url: entrada)
let semaforo = DispatchSemaphore(value: 0)
var faixaVideo: AVAssetTrack?
var faixaAudio: AVAssetTrack?
Task {
    faixaVideo = try? await asset.loadTracks(withMediaType: .video).first
    faixaAudio = try? await asset.loadTracks(withMediaType: .audio).first
    semaforo.signal()
}
semaforo.wait()
guard let video = faixaVideo else { falhar("sem faixa de vídeo") }

var tamanho = CGSize.zero
var transformacao = CGAffineTransform.identity
var fps: Float = 30
let s2 = DispatchSemaphore(value: 0)
Task {
    tamanho = (try? await video.load(.naturalSize)) ?? .zero
    transformacao = (try? await video.load(.preferredTransform)) ?? .identity
    fps = (try? await video.load(.nominalFrameRate)) ?? 30
    s2.signal()
}
s2.wait()

// escala para o lado menor caber em `lado` (nunca aumenta), dimensões pares
let escala = min(1.0, lado / Double(min(tamanho.width, tamanho.height)))
let largura = Int((Double(tamanho.width) * escala / 2).rounded()) * 2
let altura = Int((Double(tamanho.height) * escala / 2).rounded()) * 2

try? FileManager.default.removeItem(at: saida)
guard let leitor = try? AVAssetReader(asset: asset) else { falhar("não abri o vídeo") }
guard let escritor = try? AVAssetWriter(outputURL: saida, fileType: .mp4) else { falhar("não criei a saída") }
escritor.shouldOptimizeForNetworkUse = true  // começa a tocar antes de baixar tudo

let saidaVideo = AVAssetReaderTrackOutput(track: video, outputSettings: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
])
saidaVideo.alwaysCopiesSampleData = false
leitor.add(saidaVideo)
let entradaVideo = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264,
    AVVideoWidthKey: largura,
    AVVideoHeightKey: altura,
    AVVideoScalingModeKey: AVVideoScalingModeResizeAspect,
    AVVideoCompressionPropertiesKey: [
        AVVideoAverageBitRateKey: bits,
        AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel,
        AVVideoMaxKeyFrameIntervalKey: Int(max(fps, 1) * 2),
        AVVideoExpectedSourceFrameRateKey: Int(fps.rounded()),
    ],
])
entradaVideo.transform = transformacao
entradaVideo.expectsMediaDataInRealTime = false
escritor.add(entradaVideo)

var saidaAudio: AVAssetReaderTrackOutput?
var entradaAudio: AVAssetWriterInput?
if let audio = faixaAudio {
    var formato: CMFormatDescription?
    let s3 = DispatchSemaphore(value: 0)
    Task { formato = try? await audio.load(.formatDescriptions).first; s3.signal() }
    s3.wait()
    let so = AVAssetReaderTrackOutput(track: audio, outputSettings: nil)  // copia como está
    let ea = AVAssetWriterInput(mediaType: .audio, outputSettings: nil, sourceFormatHint: formato)
    ea.expectsMediaDataInRealTime = false
    if leitor.canAdd(so) && escritor.canAdd(ea) {
        leitor.add(so); escritor.add(ea)
        saidaAudio = so; entradaAudio = ea
    }
}

guard leitor.startReading() else { falhar("leitura: \(String(describing: leitor.error))") }
guard escritor.startWriting() else { falhar("escrita: \(String(describing: escritor.error))") }
escritor.startSession(atSourceTime: .zero)

let grupo = DispatchGroup()
func copiar(_ de: AVAssetReaderTrackOutput, _ para: AVAssetWriterInput, _ nome: String) {
    grupo.enter()
    let fila = DispatchQueue(label: nome)
    para.requestMediaDataWhenReady(on: fila) {
        while para.isReadyForMoreMediaData {
            if let amostra = de.copyNextSampleBuffer() {
                if !para.append(amostra) { para.markAsFinished(); grupo.leave(); return }
            } else {
                para.markAsFinished(); grupo.leave(); return
            }
        }
    }
}
copiar(saidaVideo, entradaVideo, "video")
if let so = saidaAudio, let ea = entradaAudio { copiar(so, ea, "audio") }
grupo.wait()

let s4 = DispatchSemaphore(value: 0)
escritor.finishWriting { s4.signal() }
s4.wait()
if escritor.status != .completed { falhar("falhou: \(String(describing: escritor.error))") }
print("\(largura)x\(altura)")
