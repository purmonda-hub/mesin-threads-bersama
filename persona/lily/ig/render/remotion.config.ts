// Bawaan render. Folder publik episode diberikan lewat --public-dir, timeline lewat --props.
import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setCodec('h264');
Config.setOverwriteOutput(true);
