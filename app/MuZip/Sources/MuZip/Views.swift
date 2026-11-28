import ImageIO
import MuZipCore
import SwiftUI
import UniformTypeIdentifiers

@main
struct MuZipApp: App {
    @StateObject private var model = AppModel.shared

    init() {
        NSApplication.shared.setActivationPolicy(.regular)
        let model = AppModel.shared
        if CommandLine.arguments.contains("--ask") {
            DispatchQueue.main.asyncAfter(deadline: .now() + 1) { model.autoAsk(CommandLine.arguments) }
        }
    }

    var body: some Scene {
        WindowGroup("MuZip") {
            ContentView().environmentObject(model).frame(minWidth: 980, minHeight: 600)
        }
        Settings { SettingsView().environmentObject(model).frame(width: 460) }
    }
}

struct ContentView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        NavigationSplitView {
            List(selection: $model.selected) {
                Logo(height: 34).padding(.vertical, 6)
                Section("Questions") {
                    ForEach(model.inquiries) { q in
                        VStack(alignment: .leading, spacing: 2) {
                            Text(q.question).lineLimit(2)
                            Text("\(model.channelUsed(q).rawValue) · \(q.textsSent) parts\(q.adaptive ? " · adaptive" : "")\(q.colour ? "" : " · grey")\(q.done ? "" : " · asking")")
                                .font(.caption).foregroundStyle(.secondary)
                        }.tag(q.id)
                    }
                }
            }
            .navigationSplitViewColumnWidth(min: 180, ideal: 210)
            .safeAreaInset(edge: .bottom) {
                Button { model.selected = nil } label: { Label("New question", systemImage: "plus") }
                    .buttonStyle(.borderless).padding(10)
            }
        } detail: {
            if let q = model.current {
                InquiryView(q: q)
            } else {
                NewQuestionView()
            }
        }
        .toolbar {
            ToolbarItem(placement: .principal) {
                Text(model.error ?? model.status).font(.callout).foregroundStyle(model.error == nil ? Color.secondary : Color.red).lineLimit(1)
            }
            ToolbarItem {
                Picker("Send by", selection: $model.channelKind) {
                    ForEach(ChannelKind.allCases) { Text($0.rawValue).tag($0) }
                }.pickerStyle(.segmented).frame(width: 260).help("How MuZip reaches Muse. Set the numbers in Settings (⌘,).")
            }
        }
    }
}

/// The MuZip logo (docs/logo-light.svg and logo-dark.svg, rendered into the app's Resources by make_app.sh).
struct Logo: View {
    let height: CGFloat
    @Environment(\.colorScheme) private var scheme

    var body: some View {
        if let url = Bundle.main.url(forResource: scheme == .dark ? "logo-dark" : "logo-light", withExtension: "png"),
           let img = NSImage(contentsOf: url) {
            Image(nsImage: img).resizable().scaledToFit().frame(height: height).accessibilityLabel("MuZip")
        } else {
            Text("MuZip").font(.system(size: height * 0.5, weight: .semibold))
        }
    }
}

// MARK: - Asking

struct NewQuestionView: View {
    @EnvironmentObject var model: AppModel
    @State private var photo: Photo?
    @State private var url: URL?
    @State private var question = ""
    @State private var picking = false
    @State private var targeted = false

    var body: some View {
        VStack(spacing: 16) {
            Logo(height: 56)
            ZStack {
                RoundedRectangle(cornerRadius: 12).fill(Color.secondary.opacity(targeted ? 0.18 : 0.08))
                if let photo {
                    Image(decorative: photo.image, scale: 1).resizable().scaledToFit().padding(8)
                } else {
                    VStack(spacing: 8) {
                        Image(systemName: "photo").font(.system(size: 34)).foregroundStyle(.secondary)
                        Text("Drop a photo here, or choose one").foregroundStyle(.secondary)
                        Button("Choose photo…") { picking = true }
                    }
                }
            }
            .frame(maxHeight: .infinity)
            .onDrop(of: [.fileURL], isTargeted: $targeted) { items in
                _ = items.first?.loadObject(ofClass: URL.self) { u, _ in
                    if let u { DispatchQueue.main.async { load(u) } }
                }
                return true
            }
            if let photo {
                Text("\(photo.width) × \(photo.height), \(ByteCountFormatter.string(fromByteCount: Int64(photo.fileBytes), countStyle: .file)). It stays on this Mac; Muse gets a \(Photo.side) px grey sketch, then only the close-ups it asks for.")
                    .font(.callout).foregroundStyle(.secondary)
            }
            HStack(spacing: 18) {
                Toggle("Adaptive detail", isOn: $model.adaptive)
                    .help("Close-ups of big areas are sent at 256 px instead of 128, so small things are easier to find. On a benchmark: 68% right instead of 55%, for about 40% more texts.")
                Toggle("Colour", isOn: $model.colour)
                    .help("Off: every close-up is grey, which takes fewer texts. Leave it on when the question is about a colour.")
                Spacer()
            }
            .toggleStyle(.checkbox)
            HStack {
                TextField("Is this a black widow?", text: $question).textFieldStyle(.roundedBorder).onSubmit(ask)
                Button("Photo…") { picking = true }
                Button("Ask", action: ask).keyboardShortcut(.defaultAction).disabled(photo == nil)
            }
        }
        .padding(20)
        .fileImporter(isPresented: $picking, allowedContentTypes: [.image]) { r in if case .success(let u) = r { load(u) } }
    }

    private func load(_ u: URL) {
        let access = u.startAccessingSecurityScopedResource()
        defer { if access { u.stopAccessingSecurityScopedResource() } }
        if let p = Photo(url: u) { photo = p; url = u } else { model.error = "That file isn't a photo MuZip can read." }
    }

    private func ask() {
        guard let photo else { return }
        model.ask(photo: photo, question: question.trimmingCharacters(in: .whitespacesAndNewlines))
        self.photo = nil; question = ""
    }
}

// MARK: - One question

struct InquiryView: View {
    @EnvironmentObject var model: AppModel
    let q: Inquiry

    var body: some View {
        HSplitView {
            PhotoPane(q: q).frame(minWidth: 380)
            Thread(q: q).frame(minWidth: 320)
        }
    }
}

struct PhotoPane: View {
    @EnvironmentObject var model: AppModel
    let q: Inquiry
    @State private var hover: Int?
    @State private var shown: Int?

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            GeometryReader { geo in
                let s = min(geo.size.width / CGFloat(q.photo.width), geo.size.height / CGFloat(q.photo.height))
                let w = CGFloat(q.photo.width) * s, h = CGFloat(q.photo.height) * s
                ZStack(alignment: .topLeading) {
                    Image(decorative: q.photo.image, scale: 1).resizable().frame(width: w, height: h)
                    ForEach(Array(q.closeUps.enumerated()), id: \.offset) { i, c in
                        let r = CGRect(x: c.crop.minX * s, y: c.crop.minY * s, width: c.crop.width * s, height: c.crop.height * s)
                        BoxMark(n: i + 1, colour: c.colour, rect: r, lit: hover == i || shown == i, room: geo.size)
                            .onTapGesture { shown = i }
                            .onHover { hover = $0 ? i : nil }
                    }
                }
                .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
            }
            Text("Your photo stays on this Mac. The boxes are the close-ups sent: click one, or a picture below, to see it as Muse did.").font(.caption).foregroundStyle(.secondary)
            HStack(alignment: .top, spacing: 16) {
                VStack(alignment: .leading, spacing: 6) {
                    Text("What Muse saw").font(.caption).foregroundStyle(.secondary)
                    ScrollView(.horizontal) {
                        HStack(spacing: 6) {
                            Seen(data: q.sketch, label: "sketch").onTapGesture { shown = -1 }
                            ForEach(Array(q.closeUps.enumerated()), id: \.offset) { i, c in
                                Seen(data: c.data, label: "\(i + 1)\(c.colour ? " C" : "")\(c.high ? " H" : c.search ? " S" : "")")
                                    .onHover { hover = $0 ? i : nil }
                                    .onTapGesture { shown = i }
                            }
                        }
                    }
                }
                Spacer()
                VStack(alignment: .trailing, spacing: 2) {
                    Text("Sent so far").font(.caption).foregroundStyle(.secondary)
                    Text("\(q.textsSent) parts").font(.title2.weight(.medium))
                    Text(model.channelUsed(q) == .sms ? "in \(model.texts(q)) texts" : "simulated, no texts").font(.caption).foregroundStyle(.secondary)
                    Text("\(ByteCountFormatter.string(fromByteCount: Int64(q.bytesSent), countStyle: .file)) of \(ByteCountFormatter.string(fromByteCount: Int64(q.photo.fileBytes), countStyle: .file))")
                        .font(.caption).foregroundStyle(.secondary)
                }
                .help("A part is one SMS of 153 characters, what a carrier counts; a text is one message, a few parts long.")
            }
        }
        .padding(16)
        .sheet(item: Binding(get: { shown.map(Shown.init) }, set: { shown = $0?.i })) { s in
            Enlarged(q: q, i: s.i) { shown = nil }
        }
    }
}

private struct Shown: Identifiable { let i: Int; var id: Int { i } }

/// One close-up's box on the photo, its number outside the box (above it, or below when there is no room) so it never
/// covers what Muse looked at.
struct BoxMark: View {
    let n: Int
    let colour: Bool
    let rect: CGRect
    let lit: Bool
    let room: CGSize

    var body: some View {
        let tint = colour ? Color.orange : Color.accentColor
        let above = rect.minY >= 20
        ZStack(alignment: .topLeading) {
            Rectangle().strokeBorder(tint, lineWidth: lit ? 3 : 2)
                .background(Rectangle().fill(tint.opacity(lit ? 0.15 : 0.001)))
                .frame(width: max(rect.width, 6), height: max(rect.height, 6))
                .offset(x: rect.minX, y: rect.minY)
            Text("\(n)").font(.caption.bold()).foregroundStyle(.white)
                .padding(.horizontal, 5).padding(.vertical, 1)
                .background(tint, in: RoundedRectangle(cornerRadius: 4))
                .offset(x: min(rect.minX, room.width - 24), y: above ? rect.minY - 19 : min(rect.maxY + 2, room.height - 18))
                .allowsHitTesting(false)
        }
        .contentShape(Rectangle().offset(x: rect.minX, y: rect.minY).size(width: max(rect.width, 6), height: max(rect.height, 6)))
    }
}

/// A picture as Muse got it, large, without smoothing: the sketch (i = -1) or close-up i, with what it cost.
struct Enlarged: View {
    let q: Inquiry
    let i: Int
    let close: () -> Void

    var body: some View {
        let data = i < 0 ? q.sketch : q.closeUps[i].data
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text(i < 0 ? "The sketch" : "Close-up \(i + 1)").font(.headline)
                Spacer()
                Button("Done", action: close).keyboardShortcut(.cancelAction)
            }
            if let src = CGImageSourceCreateWithData(data as CFData, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) {
                Image(decorative: img, scale: 1).resizable().interpolation(.none).scaledToFit()
                    .frame(width: 512 * CGFloat(img.width) / CGFloat(max(img.width, img.height)),
                           height: 512 * CGFloat(img.height) / CGFloat(max(img.width, img.height)))
                Text(detail(img, data)).font(.callout).foregroundStyle(.secondary)
            }
        }
        .padding(20)
    }

    private func detail(_ img: CGImage, _ data: Data) -> String {
        let base = "\(img.width)×\(img.height) px, \(data.count) bytes"
        guard i >= 0 else { return base + ", grey, the whole photo" }
        let c = q.closeUps[i]
        let x = Double(c.crop.minX) / Double(q.photo.width) * 100, y = Double(c.crop.minY) / Double(q.photo.height) * 100
        let w = Double(c.crop.width) / Double(q.photo.width) * 100, h = Double(c.crop.height) / Double(q.photo.height) * 100
        return base + (c.colour ? ", colour" : ", grey") + (c.high ? ", high detail" : "")
            + String(format: ", from %.0f%%, %.0f%% of the photo, %.0f%% × %.0f%% of it (%d × %d of its pixels)", x, y, w, h, Int(c.crop.width), Int(c.crop.height))
    }
}

/// A picture as Muse got it (decoded from the WebP sent), shown enlarged without smoothing.
struct Seen: View {
    let data: Data
    let label: String
    var body: some View {
        VStack(spacing: 2) {
            if let src = CGImageSourceCreateWithData(data as CFData, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) {
                Image(decorative: img, scale: 1).resizable().interpolation(.none).scaledToFit().frame(height: 64)
                    .help("\(img.width)×\(img.height) px, \(data.count) bytes")
            }
            Text(label).font(.caption2).foregroundStyle(.secondary)
        }
    }
}

struct Thread: View {
    @EnvironmentObject var model: AppModel
    let q: Inquiry

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                VStack(alignment: .leading, spacing: 8) {
                    ForEach(Array(q.events.enumerated()), id: \.offset) { i, e in
                        bubble(e).id(i)
                    }
                    if !q.done {
                        HStack(spacing: 6) { ProgressView().controlSize(.small); Text(model.status).font(.caption).foregroundStyle(.secondary) }
                            .padding(.top, 4).id(-1)
                    }
                }
                .padding(16)
            }
            .onChange(of: q.events.count) { _ in withAnimation { proxy.scrollTo(q.done ? q.events.count - 1 : -1) } }
        }
    }

    @ViewBuilder func bubble(_ e: Inquiry.Event) -> some View {
        switch e {
        case .asked(let question, let texts, let bytes):
            Bubble(text: question, meta: "sketch, \(Photo.side) px grey · \(bytes) bytes · \(texts) parts", mine: true)
        case .muse(let words):
            Bubble(text: words, meta: "Muse")
        case .closeUps(let cs, let texts):
            let what = cs.map { "\($0.size.0)×\($0.size.1)\($0.colour ? " colour" : " grey")\($0.high ? ", high detail" : "")" }.joined(separator: " + ")
            Bubble(text: cs.count == 1 ? "Close-up sent automatically" : "\(cs.count) close-ups sent automatically",
                   meta: "\(what) · \(cs.reduce(0) { $0 + $1.data.count }) bytes · \(texts) parts", mine: true)
        case .answer(let a):
            Bubble(text: a, meta: "answer · \(q.textsSent) parts\(model.channelUsed(q) == .sms ? " in \(model.texts(q)) texts" : "") in all", answer: true)
        case .note(let n):
            Text(n).font(.caption).foregroundStyle(.secondary)
        }
    }
}

struct Bubble: View {
    let text: String
    let meta: String
    var mine = false
    var answer = false

    var body: some View {
        HStack {
            if mine { Spacer(minLength: 40) }
            VStack(alignment: .leading, spacing: 4) {
                Text(text).textSelection(.enabled)
                Text(meta).font(.caption).foregroundStyle(.secondary)
            }
            .padding(10)
            .background(RoundedRectangle(cornerRadius: 10).fill(mine ? Color.accentColor.opacity(0.15) : Color.secondary.opacity(0.1)))
            .overlay(RoundedRectangle(cornerRadius: 10).strokeBorder(answer ? Color.green.opacity(0.7) : .clear))
            if !mine { Spacer(minLength: 40) }
        }
    }
}

// MARK: - Settings

struct SettingsView: View {
    @EnvironmentObject var model: AppModel

    var body: some View {
        Form {
            Picker("Send by", selection: $model.channelKind) { ForEach(ChannelKind.allCases) { Text($0.rawValue).tag($0) } }
            Section("SMS") {
                TextField("MuZip number", text: $model.smsNumber, prompt: Text("from .env (SMS_FROM)"))
                Stepper("Code parts per text: \(model.partsPerText)", value: $model.partsPerText, in: 1...10)
                Text("Sent from your number through Messages (turn on Text Message Forwarding on your iPhone). Muse\u{2019}s replies are read from the bridge on this Mac, through the simulator server below, so MuZip needs no Full Disk Access.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Section("This Mac") {
                TextField("Simulator server", text: $model.server)
                Text("sim/server.py: Simulated asks the router directly, with no texts; SMS reads Muse\u{2019}s replies here.").font(.caption).foregroundStyle(.secondary)
            }
        }
        .padding(20)
    }
}
