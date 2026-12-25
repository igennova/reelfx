// macOS 14+, run with osascript: cuts the main thing (an object, an animal, a person) out of one picture with the system's own Vision -> a see-through .png
ObjC.import('Foundation'); ObjC.import('Vision'); ObjC.import('CoreImage'); ObjC.import('CoreGraphics');
function run(argv) {
  const [from, to] = argv, ask = $.VNGenerateForegroundInstanceMaskRequest.alloc.init;
  const eye = $.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(from), $({}));
  if (!eye.performRequestsError($([ask]), null)) throw new Error('Vision could not read it');
  if (!ask.results.count) throw new Error('nothing stands out in this picture');
  const it = ask.results.objectAtIndex(0), buf = it.generateMaskedImageOfInstancesFromRequestHandlerCroppedToInstancesExtentError(it.allInstances, eye, true, null);
  const ok = $.CIContext.context.writePNGRepresentationOfImageToURLFormatColorSpaceOptionsError($.CIImage.imageWithCVPixelBuffer(buf), $.NSURL.fileURLWithPath(to), $.kCIFormatRGBA8, $.CGColorSpaceCreateWithName($.kCGColorSpaceSRGB), $({}), null);
  if (!ok) throw new Error('could not write it');
  return 'ok';
}
