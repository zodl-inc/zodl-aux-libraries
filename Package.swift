// swift-tools-version:6.0
import PackageDescription

// Release form, written by scripts/release_manifest.py. The XCFramework holds the values.
let package = Package(
    name: "zodl-app-config",
    platforms: [.iOS(.v16), .macOS(.v14)],
    products: [.library(name: "ZodlAppConfig", targets: ["ZodlAppConfig"])],
    targets: [
        .binaryTarget(
            name: "ZodlAppConfig",
            url: "https://github.com/zodl-inc/zodl-aux-libraries/releases/download/1.4.1/ZodlAppConfig.xcframework.zip",
            checksum: "9675ace7f1095620356c7ac123a83dd7b079ed5e8cb5d382af24f1d16b1715b6"
        )
    ]
)
