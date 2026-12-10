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
            url: "https://github.com/zodl-inc/zodl-aux-libraries/releases/download/1.3.0/ZodlAppConfig.xcframework.zip",
            checksum: "17efad4bbb0dd56a884218f3829fa8be7697c47f39bc8f0cef3441a279462e4d"
        )
    ]
)
