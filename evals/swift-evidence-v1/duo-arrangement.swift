import SwiftUI
struct FoldingView: View { var body: some View { ArrangementView { Text("First") } secondary: { Text("Second") }.arrangementViewStyle(.split) } }
