// macOS 14+, run with osascript: a photo of one person -> the person without the background (same size, .png), and where the jaw is, as JSON
ObjC.import('Foundation'); ObjC.import('Vision'); ObjC.import('CoreImage'); ObjC.import('CoreGraphics');
function run(argv) {
  const [from, to] = argv, body = $.VNGenerateForegroundInstanceMaskRequest.alloc.init, look = $.VNDetectFaceLandmarksRequest.alloc.init;
  const eye = $.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(from), $({}));
  if (!eye.performRequestsError($([body, look]), null)) throw new Error('Vision could not read it');
  if (!look.results.count) throw new Error('no face');
  if (!body.results.count) throw new Error('nothing stands out in this picture');
  const it = body.results.objectAtIndex(0), buf = it.generateMaskedImageOfInstancesFromRequestHandlerCroppedToInstancesExtentError(it.allInstances, eye, false, null);
  if (!$.CIContext.context.writePNGRepresentationOfImageToURLFormatColorSpaceOptionsError($.CIImage.imageWithCVPixelBuffer(buf), $.NSURL.fileURLWithPath(to), $.kCIFormatRGBA8, $.CGColorSpaceCreateWithName($.kCGColorSpaceSRGB), $({}), null)) throw new Error('could not write it');
  let f = null;                                                                  // the biggest face
  for (let i = 0; i < look.results.count; i++) { const g = look.results.objectAtIndex(i); if (!f || g.boundingBox.size.width > f.boundingBox.size.width) f = g; }
  const b = f.boundingBox, jaw = f.landmarks.faceContour;
  return JSON.stringify({ box: [b.origin.x, b.origin.y, b.size.width, b.size.height], jaw: ObjC.unwrap($.NSData.dataWithBytesLength(jaw.normalizedPoints, 16 * Number(jaw.pointCount)).base64EncodedStringWithOptions(0)) });
}
