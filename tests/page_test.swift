// Mac only. Loads a review page in a hidden WebKit view, runs a test script in it and prints the result.
// Build:  swiftc -O tests/page_test.swift -o /tmp/page_test
// Run:    python3 scripts/review.py --list tests/data/phone.vcf --work /tmp/w --name t --home 31 &
//         /tmp/page_test http://127.0.0.1:8791/ tests/page_edit_test.js       (then kill the page)
//         (page_keep_test.js is for a page with --list tests/data/google.vcf --mode keep)
// The script is the body of an async function that returns a string (JSON of what it saw).
import Cocoa
import WebKit

let args = CommandLine.arguments
let url = URL(string: args[1])!
let body = try! String(contentsOfFile: args[2])
let app = NSApplication.shared
let web = WKWebView(frame: NSRect(x: 0, y: 0, width: 900, height: 900))

class Nav: NSObject, WKNavigationDelegate {
    func webView(_ w: WKWebView, didFinish n: WKNavigation!) {
        w.callAsyncJavaScript(body, arguments: [:], in: nil, in: .page) { r in
            switch r {
            case .success(let v): print(v ?? "nil")
            case .failure(let e): print("JS ERROR: \(e)")
            }
            exit(0)
        }
    }
    func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { print("LOAD ERROR \(e)"); exit(1) }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { print("LOAD ERROR \(e)"); exit(1) }
}
let nav = Nav()
web.navigationDelegate = nav
web.load(URLRequest(url: url))
DispatchQueue.main.asyncAfter(deadline: .now() + 30) { print("TIMEOUT"); exit(2) }
app.run()
