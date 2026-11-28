import Foundation
import MuZipCore
import SwiftUI
import UIKit

/// How the iPhone app reaches the MuZip number. iOS lets no app send or read texts by itself, so SMS goes through
/// two Shortcuts the person sets up once (see SetupView): "MuZip Send" sends what MuZip hands it, and a Message
/// automation hands every text from the MuZip number back to MuZip (muzip://reply?text=...).
enum PhoneChannel: String, CaseIterable, Identifiable {
    case sms = "SMS", simulated = "Simulated"
    var id: String { rawValue }
}

@MainActor
final class PhoneModel: ObservableObject {
    @Published var inquiries: [Inquiry] = []
    @Published var status = "Ready"
    @Published var error: String?
    @Published var path: [UUID] = []

    @AppStorage("channel") var channel: PhoneChannel = .sms
    @AppStorage("smsNumber") var smsNumber = ""   // for reference only: the "MuZip Send" shortcut holds the number
    @AppStorage("macServer") var macServer = "http://your-mac.local:8765"
    @AppStorage("shortcutName") var shortcutName = "MuZip Send"
    @AppStorage("partsPerText") var partsPerText = 3
    @AppStorage("adaptive") var adaptive = false   // adaptive detail: close-ups of big areas at 256 px (more right, more texts)
    @AppStorage("colour") var colour = true        // off: every close-up grey (fewer texts)

    private var channelOf: [UUID: PhoneChannel] = [:]
    private var textsOf: [UUID: Int] = [:]
    /// Messages sent for `q` by SMS (each a few code parts); `q.textsSent` counts the SMS parts, what a carrier counts.
    func texts(_ q: Inquiry) -> Int { textsOf[q.id] ?? 0 }
    static let separator = "~~~"         // between texts, for the Shortcut's "Split Text"

    var open: Inquiry? { inquiries.first { !$0.done } }
    func inquiry(_ id: UUID) -> Inquiry? { inquiries.first { $0.id == id } }
    func channelUsed(_ q: Inquiry) -> PhoneChannel { channelOf[q.id] ?? channel }

    func ask(photo: Photo, question: String) {
        let q = Inquiry(photo: photo, question: question.isEmpty ? "What is this?" : question, adaptive: adaptive, colour: colour)
        inquiries.insert(q, at: 0)
        channelOf[q.id] = channel
        path = [q.id]
        send(q.start(), for: q)
    }

    /// A text from the MuZip number (from the Shortcuts automation's URL, a paste, or the Mac): on to the open question,
    /// and its close-ups straight back.
    func receive(_ text: String) {
        guard let q = open else { status = "No open question for that reply"; return }
        if let back = q.receive(text) {
            send(back, for: q)
        } else if q.done {
            status = "Answered: \(q.textsSent) parts, \(q.bytesSent.formatted()) bytes sent"
        }
        objectWillChange.send()
    }

    func handle(url: URL) {
        guard url.scheme == "muzip", url.host == "reply",
              let text = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems?.first(where: { $0.name == "text" })?.value
        else { return }
        receive(text)
    }

    func pasteReply() {
        if let s = UIPasteboard.general.string, !s.isEmpty { receive(s) } else { error = "The clipboard has no text." }
    }

    private func send(_ message: String, for q: Inquiry) {
        error = nil
        let how = channelOf[q.id] ?? channel
        let texts = Codes.texts(message, partsPerText: partsPerText)
        if how == .sms { textsOf[q.id, default: 0] += texts.count }
        status = how == .sms ? "Sending \(Codes.smsParts(message)) parts in \(texts.count) texts…" : "Sending \(Codes.smsParts(message)) parts, simulated…"
        objectWillChange.send()
        switch how {
        case .sms: sendBySMS(texts)
        case .simulated: sendSimulated(message)
        }
    }

    /// The Shortcut gets the texts joined by "~~~" lines; it splits them and sends each to the MuZip number.
    private func sendBySMS(_ texts: [String]) {
        let q = strictQuery([("name", shortcutName), ("input", "text"),
                             ("text", texts.joined(separator: "\n\(PhoneModel.separator)\n")), ("x-success", "muzip://sent")])
        open(URL(string: "shortcuts://x-callback-url/run-shortcut?" + q), else: "Couldn't open Shortcuts. Set up \"\(shortcutName)\" first (Settings → Set up SMS).")
        status = "Waiting for Muse's text…"
    }

    private func sendSimulated(_ message: String) {
        guard let url = URL(string: macServer)?.appendingPathComponent("api/phone/ask") else { error = "Set your Mac's address in Settings."; return }
        Task {
            do {
                var r = URLRequest(url: url)
                r.httpMethod = "POST"; r.timeoutInterval = 180
                r.setValue("application/json", forHTTPHeaderField: "Content-Type")
                r.httpBody = try JSONSerialization.data(withJSONObject: ["who": "iphone:sim", "text": message])
                let (data, _) = try await URLSession.shared.data(for: r)
                let reply = (try JSONSerialization.jsonObject(with: data) as? [String: Any])?["text"] as? String ?? ""
                receive(reply)
            } catch {
                self.error = "Couldn't reach the simulator on your Mac (\(error.localizedDescription))."
            }
        }
    }

    private func open(_ url: URL?, else message: String) {
        guard let url else { error = message; return }
        UIApplication.shared.open(url) { ok in if !ok { Task { @MainActor in self.error = message } } }
    }
}

/// A query string with every character outside A-Z a-z 0-9 - . _ ~ percent-encoded: URLComponents leaves "+" as it is,
/// and Shortcuts read a bare "+" as a space, which breaks the codes' base64.
func strictQuery(_ items: [(String, String)]) -> String {
    let ok = CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
    return items.map { "\($0.0)=\($0.1.addingPercentEncoding(withAllowedCharacters: ok)!)" }.joined(separator: "&")
}
