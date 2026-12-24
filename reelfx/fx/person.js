// macOS only, run with osascript: finds the people in every picture of a folder with the system's own Vision -> grey masks (.png) in another folder
ObjC.import('Foundation'); ObjC.import('Vision'); ObjC.import('CoreImage'); ObjC.import('CoreGraphics');
function run(argv) {
  const [from, to] = argv, fm = $.NSFileManager.defaultManager, ctx = $.CIContext.context;
  const names = ObjC.deepUnwrap(fm.contentsOfDirectoryAtPathError(from, null)).filter(f => /\.jpg$/.test(f)).sort();
  const grey = $.CGColorSpaceCreateDeviceGray(), ask = $.VNGeneratePersonSegmentationRequest.alloc.init;
  ask.qualityLevel = 0; ask.outputPixelFormat = 0x4C303038;                     // accurate; one byte per pixel
  const eye = $.VNSequenceRequestHandler.alloc.init;
  for (const f of names) {
    if (!eye.performRequestsOnImageURLError($([ask]), $.NSURL.fileURLWithPath(from + '/' + f), null)) throw new Error('Vision could not read ' + f);
    const im = $.CIImage.imageWithCVPixelBuffer(ask.results.objectAtIndex(0).pixelBuffer);
    ctx.writePNGRepresentationOfImageToURLFormatColorSpaceOptionsError(im, $.NSURL.fileURLWithPath(to + '/' + f.replace('.jpg', '.png')), $.kCIFormatL8, grey, $({}), null);
  }
  return String(names.length);
}
