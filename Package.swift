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
            url: "https://github.com/zodl-inc/zodl-aux-libraries/releases/download/1.4.0/ZodlAppConfig.xcframework.zip",
            checksum: "e6a48b0a43c371fcee73100cdafff5670bb3981ba61ced3762b0b0d72445d30d"
        )
    ]
)
