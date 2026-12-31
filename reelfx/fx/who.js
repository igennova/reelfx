// macOS 12+, run with osascript: a picture -> where its people are, from any side, as a small white-on-black PNG
ObjC.import('Foundation'); ObjC.import('Vision'); ObjC.import('CoreImage'); ObjC.import('CoreGraphics');
function run(argv) {
  const [from, to] = argv, body = $.VNGeneratePersonSegmentationRequest.alloc.init; body.qualityLevel = 0;
  const eye = $.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(from), $({}));
  if (!eye.performRequestsError($([body]), null) || !body.results.count) throw new Error('Vision could not read it');
  const im = $.CIImage.imageWithCVPixelBuffer(body.results.objectAtIndex(0).pixelBuffer);
  if (!$.CIContext.context.writePNGRepresentationOfImageToURLFormatColorSpaceOptionsError(im, $.NSURL.fileURLWithPath(to), $.kCIFormatRGBA8, $.CGColorSpaceCreateWithName($.kCGColorSpaceSRGB), $({}), null)) throw new Error('could not write it');
}
