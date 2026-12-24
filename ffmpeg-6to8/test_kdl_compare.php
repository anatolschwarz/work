<?php
/*****************************
	Change log:

	fix KProcessExecutionData::parseLogFile to work with S3
	2025-04-12
	disable detectScenecut
	on detectShiftPSNR call use rendData, to reduce frame size scale up
	2025-04-15
	Leave VMAF flow when video stream is missing
	2026-12-23
	detectShiftPSNR - detect also a rendition that is early vs the source (negative shift)
 */
 
/*****************************
 * Includes & Globals
 */
ini_set("memory_limit","512M");

if(!isset($TEST_COMPARE_AS_LIB)) {
	//require_once("/opt/kaltura/app/batch/bootstrap.php");
	require_once "/opt/kaltura/app/alpha/scripts/bootstrap.php";
#	require_once "/opt/kaltura/app/batch/client/KalturaTypes.php";
require_once "/opt/kaltura/app/tests/lib/KalturaTypes.php";

	require_once "KFFMpegMediaParser.php";

	include_once('KMediaQualityMeasurementUtils.php');
	include_once('KMediaQualityMeasurement.php');
	include_once('KDLTestBenchUtils.php');
}
///////////////////////////////////////////////////////////////////////////////
// VMAF checks 
//
	class testCompareAppParamsData extends KMediaQualityMeasurementSetup {
		public $file = null;
		public $source = null;
		public $file2 = null;
		public $logFile = null;
		public $psnr = 0;
		public $vmaf = 0;
		public $duration = 0;
		public $flavorMapping = null;
		public $altFfmpegFolder = null;
//
		public function __construct() {
			$this->vmafModelPath = 'model/vmaf_v0.6.1.json';
		}
		
		public $usage = array("",
					"Samples",
					"\tphp test_memcache.php -concurrent 40 -cmd @file.cmd -action asyncconvert -token 203422 | tee /tmp/aaa_mgr.log",
					"\tphp test_memcache.php -action scheduler -count 40 -token 203422 |tee /tmp/aaa_sch.log"
		);
	}
///////////////////////////////////////////////////////////////////////////////
	/*****************************
	 * compareFiles
	 */
	function compareFiles($fileName1, $fileName2, $sourceName1, $sourceName2, $setup, $vqmDual=null)
	{
/**/
		$fieldsToCompare = array(
"fileSize"=>"20%",
"containerFormat"=>null,
"containerId"=>null,
"containerDuration"=>500, // msec
"containerBitRate"=>"20%",

"audioFormat"=>null,
"audioCodecId"=>null,
"audioDuration"=>500, // msec
"audioBitRate"=>"20%",
"audioChannels"=>null,
"audioSamplingRate"=>null,
"audioResolution"=>null,

"videoFormat"=>null,
"videoCodecId"=>null,
"videoDuration"=>500, // msec
"videoBitRate"=>"5%",
"videoBitRateMode"=>null,
"videoWidth"=>null,
"videoHeight"=>null,
"videoFrameRate"=>null,
"videoDar"=>null,
"videoRotation"=>null,
"scanType"=>null,
"contentStreams"=>null,
		);
		KalturaLog::log(print_r($setup,1));
//die;
		$duration = $setup->duration;
		$tmpFolder = $setup->tmpFolder;
		$ffmpegBin = $setup->ffmpegBin;
		
		$rvStr = null;
		$medPrsr = new KFFMpegMediaParser($fileName1, $setup->ffmpegBin, $setup->ffprobeBin);
		$fileData1=$medPrsr->getMediaInfo();
		$fileData1->fileName = $fileName1;
		if(isset($fileData1->contentStreams)) $fileData1->contentStreams = json_decode($fileData1->contentStreams);

		$medPrsr = new KFFMpegMediaParser($fileName2, $setup->ffmpegBin, $setup->ffprobeBin);
		$fileData2=$medPrsr->getMediaInfo();
		$fileData2->fileName = $fileName2;
		if(isset($fileData2->contentStreams)) $fileData2->contentStreams = json_decode($fileData2->contentStreams);

		if(!isset($fileData1)) $rvStr = "NO-mdInf1,$fileName1";
		if(!isset($fileData2)) {
			if(isset($rvStr)) $rvStr.= ",";
			$rvStr = "NO-mdInf2,$fileName2";
		}
		if(isset($rvStr)){
			KalturaLog::log("source($sourceName1)");
			$rvStr = "RESULT:BAD, files($rvStr)";
			KalturaLog::log($rvStr);
			return $rvStr;
		}

/**/
$sourceFieldsToCompare = array(
	"containerDuration"=>500,
	"contentStreams"=>null,
//	"audioDuration"=>500,
//	"videoDuration"=>500,
//	"videoFrameRate"=>null,
);
		if(isset($fileData1->contentStreams->video)) {
			$sourceFieldsToCompare["videoDuration"]=500;
			$sourceFieldsToCompare["videoFrameRate"]=null;
		}
		if(isset($fileData1->contentStreams->audio)) {
			$sourceFieldsToCompare["audioDuration"]=500;
		}

		if(isset($sourceName1)) {
			$vq1 = compareFileDataToSource($fileData1, $sourceName1, $setup, $sourceFieldsToCompare);
		}
		if(isset($sourceName2)) {
			$vq2 = compareFileDataToSource($fileData2, $sourceName2, $setup, $sourceFieldsToCompare);
		}
		if(isset($vq1->psnr) && isset($vq2->psnr)){
			$vqmMsg = KVQMPsnrStats::Compare($vq1->psnr, $vq2->psnr);
		}
		else {
			$vqmMsg ="PSNR:NA";
		}
		
		if(isset($vq1->vmaf->score) && isset($vq2->vmaf->score)){
			$vqmMsg.= ";".KVQMVmafStats::Compare($vq1->vmaf, $vq2->vmaf, $fileData2->videoWidth, $fileData2->videoHeight);
		}
		else {
			$vqmMsg.= ";VMAF:NA";
		}

		if($vq1->analysis["compareObjects"]==$vq2->analysis["compareObjects"]) {
			$sourceCompareGrade = "OK";
		}
		else {
			$sourceCompareGrade = "BAD";
		}
		$sourceCompareGradeExt = null;
		$sourceCompareStr = "SourceCompare:$sourceCompareGrade";

		if(isset($vq1->analysis["compareObjects"])) {
			$sourceCompareStr.= "/1st:BAD(".$vq1->analysis["compareObjects"].")";
			$sourceCompareGradeExt.= "/1st:BAD";
		}
		else {
			$sourceCompareStr.= "/1st:OK";
			$sourceCompareGradeExt.= "/1st:OK";
		}
		if(isset($vq2->analysis["compareObjects"])) {
			$sourceCompareStr.= ";2nd:BAD(".$vq2->analysis["compareObjects"].")";
			$sourceCompareGradeExt.= ";2nd:BAD";
		}
		else {
			$sourceCompareStr.= ",2nd:OK";
			$sourceCompareGradeExt.= ";2nd:OK";
		}
		if($sourceCompareGrade!="OK" && isset($sourceCompareGradeExt))
			$sourceCompareGrade.= $sourceCompareGradeExt;
		$rvStr = compareObjects($fileData1, $fileData2, $fieldsToCompare);
		if(!isset($rvStr)){
			if((!isset($sourceCompareStr) || strpos($sourceCompareStr,"SourceCompare:BAD")===false)
			&& strpos($vqmMsg,"PSNR:BAD")===false && strpos($vqmMsg,"VMAF:BAD")===false){
				KalturaLog::log("source($sourceName1)");
				$rvStr = "RESULT:OK;$vqmMsg;$sourceCompareStr;files($fileName1,$fileName2)";
				KalturaLog::log($rvStr);
			}
			else {
				$rvStr = "$vqmMsg;$sourceCompareStr";
				KalturaLog::log("source($sourceName1)");
				$rvStr = "RESULT:BAD;$rvStr;files($fileName1,$fileName2)";
				KalturaLog::log($rvStr);
			}
		}
		else {
			$rvStr.= ";$vqmMsg;$sourceCompareStr";
			KalturaLog::log("source($sourceName1)");
			$rvStr = "RESULT:BAD==>$rvStr;files($fileName1,$fileName2)";
			KalturaLog::log($rvStr);
		}
		if(isset($vqmDual)){
			$vqmDual->vqm1 = $vq1;
			$vqmDual->vqm2 = $vq2;
			$vqmDual->analysis["sourceCompareGrade"] = $sourceCompareGrade;
			
			if(isset($vq1->psnr->score) && isset($vq2->psnr->score)){
				$grade = KVQMPsnrStats::DiffGrade($vq1->psnr, $vq2->psnr);
				if($vq1->psnr->score > $vq2->psnr->score && $vq1->psnr->score/$vq2->psnr->score>1.001)
					$vqmDual->analysis["psnrCompare"] = "$grade/+1st";
				else if($vq1->psnr->score < $vq2->psnr->score && $vq2->psnr->score/$vq1->psnr->score>1.001)
					$vqmDual->analysis["psnrCompare"] = "$grade/+2nd";
				else 
					$vqmDual->analysis["psnrCompare"] = $grade;
			}
			$grade = KVQMVmafStats::DiffGrade($vq1->vmaf, $vq2->vmaf);
			if($vq1->vmaf->score > $vq2->vmaf->score && $vq1->vmaf->score/$vq2->vmaf->score>1.001)
				$vqmDual->analysis["vmafCompare"] = "$grade/+1st";
			else if($vq1->vmaf->score < $vq2->vmaf->score && $vq2->vmaf->score/$vq1->vmaf->score>1.001)
				$vqmDual->analysis["vmafCompare"] = "$grade/+2nd";
			else 
				$vqmDual->analysis["vmafCompare"] = $grade;
		}
		return $rvStr;
	}

	/*****************************
	 * compareFileToSource
	 */
	function compareFileToSource($fileName, $sourceName, $setup, $fieldsToCompare=null)
	{
		KalturaLog::log("In");
		$medPrsr = new KFFMpegMediaParser($fileName, $setup->ffmpegBin, $setup->ffprobeBin);
		$fileData = $medPrsr->getMediaInfo();
		$fileData->fileName = $fileName;
		if(isset($fileData->contentStreams)) $fileData->contentStreams = json_decode($fileData->contentStreams);

		if(!isset($sourceFieldsToCompare)) {
			$sourceFieldsToCompare = array(
				"containerDuration"=>500,
				"audioDuration"=>500,
				"videoDuration"=>500,
				"contentStreams"=>null,
				"videoFrameRate"=>null,
			);
		}
		$compareRv = compareFileDataToSource($fileData, $sourceName, $setup, $sourceFieldsToCompare);
		KalturaLog::log(print_r($compareRv,1));
		if(isset($compareRv->analysis["compareObjects"])) {
			$sourceCompareStr = "RESULT:BAD(".$compareRv->analysis["compareObjects"].")";
		}
		else $sourceCompareStr = "RESULT:OK";
		if(isset($compareRv->psnr)){
			$psnr = $compareRv->psnr;
			$sourceCompareStr.= ",PSNR:$psnr->score(".$compareRv->analysis["psnrGrade"].")";
		}
		else if(isset($compareRv->vmaf->score)){
			$vmaf = $compareRv->vmaf;
			$sourceCompareStr.= ",VMAF:$vmaf->score(".$compareRv->analysis["vmafGrade"].")";
		}
		$sourceCompareStr.= ",file($fileName)";
		KalturaLog::log("source($sourceName)");
		KalturaLog::log($sourceCompareStr);
		return $compareRv;
	}
	
	/*****************************
	 * compareFileDataToSource
	 */
	function compareFileDataToSource($fileData, $sourceName, $setup, $fieldsToCompare)
	{
		KalturaLog::log("In");
		if(!isset($sourceName)){
			return null;
		}
		if(isset($setup->altFfmpegFolder)) {
			$localSetup = clone $setup;
			$localSetup->ffmpegBin 	= $setup->altFfmpegFolder."/ffmpeg.sh";
			$localSetup->ffprobeBin = $setup->altFfmpegFolder."/ffprobe.sh";
			$localSetup->vmafBin 	= $setup->altFfmpegFolder."/vmafossexec.sh";
		}
		else
			$localSetup = $setup;
		$medPrsr = new KFFMpegMediaParser($sourceName, $localSetup->ffmpegBin, $localSetup->ffprobeBin);
		$sourceData=$medPrsr->getMediaInfo();
		$sourceData->fileName = $sourceName;
		if(isset($sourceData->contentStreams)) $sourceData->contentStreams = json_decode($sourceData->contentStreams);

		if(!isset($sourceData)){
			return null;
		}

		$compareSrcRv = new stdClass();
		$compareSrcRv->analysis["compareObjects"] = compareObjects($sourceData, $fileData, $fieldsToCompare);
		
		$localSetup->height = 'asset';
		if(isset($localSetup->psnr) && $localSetup->psnr>0) {
			$vqm = new KMediaQualityPsnr($localSetup);
			$vqmParams = $vqm->Initialize($sourceData, $fileData);
			$compareSrcRv->psnr = $vqm->Calculate();
			$compareSrcRv->psnr->score = round($compareSrcRv->psnr->score,3);
			$compareSrcRv->analysis["psnrGrade"] = $compareSrcRv->psnr->Grade();
		}
		else {
			$compareSrcRv->psnr = null;
		}
		if(isset($localSetup->vmaf) && $localSetup->vmaf>0) {
//			$vqm = new KMediaQualityVmaf($localSetup);
//			$vqmParams = $vqm->Initialize($sourceData, $fileData);
//			$compareSrcRv->vmaf = $vqm->Calculate();
			$compareSrcRv->vmaf = calcSampledVMAF($fileData, $sourceData, $localSetup, 		
				$localSetup->start, $localSetup->samplesCount, $localSetup->duration);
			if(isset($compareSrcRv->vmaf))
				$compareSrcRv->analysis["vmafGrade"] = $compareSrcRv->vmaf->GradePerFrameSize($sourceData->videoWidth, $sourceData->videoHeight);
			
		}
		else {
			if($setup->vmaf==1) $compareSrcRv->vmaf->score = null;
			$compareSrcRv->analysis["vmafGrade"] = "";
		}
		$compareSrcRv->analysis["videoBitrate"] = $fileData->videoBitRate;
		return $compareSrcRv;
	}
	
	/*****************************
	 * setVmafBins
	 */
	function setVmafBins($setup)
	{
KalturaLog::log("In:".print_r($setup,1));
		if(file_exists($setup->ffmpegBin)){
			$ffmpegBinDir = dirname(realpath($setup->ffmpegBin));
		}
		else {
			$ffmpegBinDir = system("whereis $setup->ffmpegBin");
			$ffmpegBinDir = trim(substr($ffmpegBinDir,strlen($setup->ffmpegBin)+1));
			$ffmpegBinDir = explode(' ',$ffmpegBinDir);$ffmpegBinDir = $ffmpegBinDir[0];
			$ffmpegBinDir = dirname(realpath($ffmpegBinDir));
		}
		
		if($setup->vmaf==1 && isset($setup->vmafBin) && !file_exists($setup->vmafBin)){
			$setup->vmafBin = "$ffmpegBinDir/$setup->vmafBin";
		}
		$setup->ffmpegVersion=getFFMpegVersion($setup->ffmpegBin);
		if(isset($setup->vmafModelPath)){
			if(!file_exists($setup->vmafModelPath))
				$setup->vmafModelPath = "$ffmpegBinDir/$setup->vmafModelPath";
		}
		else {
//			if((int)($setup->ffmpegVersion)<6)
				$setup->vmafModelPath = "$ffmpegBinDir/model/vmaf_v0.6.1.json";
//			else
//				$setup->vmafModelPath = "$ffmpegBinDir/model/vmaf_v0.6.1.pkl";	
		}
KalturaLog::log("Out:".print_r($setup,1));
		return $setup;
	}

///////////////////////////////////////////////////////////////////////////////
	/*****************************
	 * compareZZZ
	 */
	function compareZZZ($rendName, $sourceName, $setup)
	{	
		$sampleStart = $setup->start;
		$samplesCount = $setup->samplesCount;
		$duration = $setup->duration;
		
		$shiftSampleDur = 2;
		$shiftDetectDur = 0.5;
		
KalturaLog::log("In");
		{
			$medPrsr = new KFFMpegMediaParser($sourceName, $setup->ffmpegBin, $setup->ffprobeBin);
			$sourceData = $medPrsr->getMediaInfo();
			$sourceData->fileName = $sourceName;
			if(isset($sourceData->contentStreams)) $sourceData->contentStreams = json_decode($sourceData->contentStreams);
		
			$medPrsr = new KFFMpegMediaParser($rendName, $setup->ffmpegBin, $setup->ffprobeBin);
			$rendData = $medPrsr->getMediaInfo();
			$rendData->fileName = $rendName;
			if(isset($rendData->contentStreams)) $rendData->contentStreams = json_decode($rendData->contentStreams);
		}
//		$vmafScore = calcVMAFonInterval($rendData, $sourceData, $setup, $sampleStart, $duration);
		$vmafScore = calcSampledVMAF($rendData, $sourceData, $setup, $sampleStart, $samplesCount, $duration);
		KalturaLog::log($vmafScore);
	}
	
	/*****************************
	 * calcSampledVMAF
	 */
	function calcSampledVMAF($rendData, $sourceData, $setup, $sampleStart=0, $samplesCount=1, $duration=0)
	{
KalturaLog::log(print_r($setup,1));
KalturaLog::log("sampleStart:$sampleStart, samplesCount:$samplesCount,duration:$duration");
//die;
		if(!(isset($sourceData->videoWidth) && isset($sourceData->videoHeight) 
			&& isset($rendData->videoWidth) && isset($rendData->videoHeight))) {
				KalturaLog::log("No video content. Leaving.");
				return null;
		}
		$sampleStart = $sampleStart==0?0.001: $sampleStart;
		
		if($duration==0)
			$duration = $sourceData->videoDuration/1000;
		
		if(!(isset($samplesCount) && $samplesCount>0))
			$samplesCount = 1;
		
		if($samplesCount==1) {
			return calcVMAFonInterval($rendData, $sourceData, $setup, $sampleStart, $duration);
		}	
		if(isset($setup->sampleInterval) && $setup->sampleInterval>0)
			$sampleInterval = $setup->sampleInterval;
		else $sampleInterval = 2;
		
		$step = round($duration/$samplesCount,4);
		$vmafScoreArr = array(); $tmpSum = 0;
		for($start=$sampleStart; $start<$sampleStart+$duration;$start+=$step) {
			$vqSt = calcVMAFonInterval($rendData, $sourceData, $setup, $start, $sampleInterval);
			$vmafScoreArr[strval($start)] = $vqSt;
			$tmpSum+= $vqSt->score;
		}
		if(count($vmafScoreArr)==0) {
			KalturaLog::log("VMAF scores. Leaving.");
			return null;
		}
		KalturaLog::log(print_r($vmafScoreArr,1));
		$vmafScore = round($tmpSum/count($vmafScoreArr),5);
		$vqSt = new KVQMVmafStats(round($vmafScore,3));
		KalturaLog::log("VMAF:$vqSt->score");
		return $vqSt;
	}
	
	/*****************************
	 * calcVMAFonInterval
	 */
	function calcVMAFonInterval($rendData, $sourceData, $setup, $sampleStart, $duration)
	{
		$startedAt = time();
		$shiftSampleDur = 2;
		$shiftDetectDur = 0.5;

		if(!isset($rendData->contentStreams->video)) {
			KalturaLog::log("Audio ONLY! skipping");
			$vqSt = new KVQMVmafStats(0);
			$vqSt->startedAt = $startedAt;
			$vqSt->finishedAt = time();
			return $vqSt;
		}

		$shift=detectShift($rendData->fileName, $sourceData->fileName, $setup->ffmpegBin, $sourceData, $sampleStart, $shiftSampleDur, $shiftDetectDur);
		if($shift===false)
			$shift=detectShiftPSNR($rendData->fileName, $sourceData->fileName, $setup->ffmpegBin, $rendData, $sampleStart, $shiftSampleDur, $shiftDetectDur);
		$srcFilters = "[1:v]";
		$rndFilters = "[0:v]";
			// No transpose for rotated sources - ffmpeg (2.7 and up) rotates them by itself
		if($sourceData->videoHeight!=$rendData->videoHeight || $sourceData->videoWidth!=$rendData->videoWidth)
			$srcFilters.= "scale=$rendData->videoWidth:$rendData->videoHeight:flags=bicubic,";
			// Set the framerate to match various source/rendition cases
		if($sourceData->videoFrameRate!=$rendData->videoFrameRate) {
			if(isset($sourceData->videoFrameRate) && $sourceData->videoFrameRate>0)
				$rndFilters.= "fps=fps=$sourceData->videoFrameRate,";
			else if(isset($rendData->videoFrameRate) && $rendData->videoFrameRate>0)
				$rndFilters.= "fps=fps=$rendData->videoFrameRate,";
			else
				$rndFilters.= "fps=fps=15,";
		}
		
		$rndFilters.= "setpts=PTS-STARTPTS[rendition]";
		
		$srcFilters.= "setpts=PTS-STARTPTS[source]";
		
		$sourceRealFilename  = kFile::realPath($sourceData->fileName);
		$rendRealFilename  = kFile::realPath($rendData->fileName);

			// Negative shift - the rendition is early, so start the source later
		$cmdLine = "$setup->ffmpegBin -t $duration -ss ".($sampleStart+max(0,$shift));
kBatchUtils::addReconnectParams("http", $rendRealFilename, $cmdLine);
		$cmdLine.= " -i \"$rendRealFilename\" -t $duration -ss ".($sampleStart+max(0,-$shift));
kBatchUtils::addReconnectParams("http", $sourceRealFilename, $cmdLine);
		$cmdLine.= " -i \"$sourceRealFilename\" -lavfi \"";
		$cmdLine.= "$rndFilters;";
		$cmdLine.= "$srcFilters;";
		if($setup->ffmpegVersion<6)
			$cmdLine.= "[rendition][source]libvmaf=model_path=$setup->vmafModelPath\" -f null - 2>&1";
		else 
			$cmdLine.= "[rendition][source]libvmaf=model=path=$setup->vmafModelPath\" -f null - 2>&1";
		KalturaLog::log($cmdLine);
//die;		

		$lastLine=exec($cmdLine , $outputArr, $rv);
		if($rv!=0) {
			KalturaLog::log(print_r($outputArr,1));
			KalturaLog::log("ERR:$rv");
			die;
		}
		$line = strstr($lastLine,"VMAF");
		sscanf($line,"VMAF score: %g", $vmafScore);
		KalturaLog::log($vmafScore);
		$vqSt = new KVQMVmafStats(round($vmafScore,3));
		$vqSt->startedAt = $startedAt;
		$vqSt->finishedAt = time();
		KalturaLog::log("VMAF:$vqSt->score");
		return $vqSt;
	}
	
	/*****************************
	 * detectShift
	 */
	function detectShift($rendName, $sourceName, $ffmpegBin, $srcFileData, $sampleStart=0, $sampleDur=2,$detectDuration = 0.5)
	{
KalturaLog::log("$rendName, $sourceName, $sampleStart, $sampleDur");
#ffmpeg -t 30 -i /web/content/shared/tmp/ARM-TESTS/ffm6_x265_41_av1.arm4/1_yrx3oh8l_1_f73zw4jl -vf "select='gt(scene,0.3)',metadata=print" -f null -
		$sourceRealFilename  = kFile::realPath($sourceName);
		$rendRealFilename  = kFile::realPath($rendName);

		$srcTm=detectScenecut($sourceRealFilename,$ffmpegBin, $sampleStart);
		$rndTm=detectScenecut($rendName,$ffmpegBin, $sampleStart);
		if($srcTm===false || $rndTm===false){
			return false;
		}
		$shift=$rndTm-$srcTm;
		KalturaLog::log("shift:$shift");
		return $shift;
	}
	
	/*****************************
	 * detectScenecut
	 */
	function detectScenecut($fileName, $ffmpegBin="ffmpeg", $start=0, $interval=20)
	{
KalturaLog::log("fileName:$fileName, start:$start, interval:$interval");
return false;
		$realFilename  = kFile::realPath($fileName);

		if($start==0) 
			$cmdLine = "$ffmpegBin -t $interval";
		else $cmdLine = "$ffmpegBin -ss $start -t $interval";
		kBatchUtils::addReconnectParams("http", $realFilename, $cmdLine);
		$cmdLine.= " -i \"$realFilename\" -map v -vf \"select='gt(scene,0.3)',metadata=print\" -f null - 2>&1";
		KalturaLog::log($cmdLine);

		$lastLine=exec($cmdLine , $outputArr, $rv);
		foreach($outputArr as $line) {
			if(strstr($line,"Parsed_metadata_1")!==false){
				$auxStr="pts_time:";
				if(($pos=strpos($line, $auxStr))!==false){
					$sceneCutTm=substr($line, $pos+strlen($auxStr));
					KalturaLog::log("sceneCutTm:$sceneCutTm");
					return $sceneCutTm;
				}
			}
		}
		KalturaLog::log("scenecut not found ");
		return false;
	}
	
	/*****************************
	 * detectShiftPSNR
	 */
	function detectShiftPSNR($rendName, $sourceName, $ffmpegBin, $fileData, $sampleStart=0, $sampleDur=2,$detectDuration = 0.5, $earlyDuration = 0.1)
	{		
		$frameDur = 1/$fileData->videoFrameRate;
		$val=0;$prev=-1;$shift=0;
		$filterFormatTmpl = "trim=start=%g:duration=$sampleDur,";
		$filterFormatTmpl.= "scale=$fileData->videoWidth:$fileData->videoHeight:flags=bicubic,";
		$filterFormatTmpl.= "setpts=PTS-STARTPTS";

			// Offsets in whole frames. 0 goes first, to win the ties on still content
		$frames = array(0);
		for($i=1; $i*$frameDur<$detectDuration-$earlyDuration; $i++) $frames[] = $i;
		for($i=1; $i<=ceil(round($earlyDuration/$frameDur,3)); $i++) $frames[] = -$i;
		foreach($frames as $i) {
			$offset = $i*$frameDur;
			$rendFilterStr = sprintf($filterFormatTmpl,max(0,$offset));
			$sourceFilterStr = sprintf($filterFormatTmpl,max(0,-$offset));
			$val=executePSNRonInterval($rendName, $sourceName, $ffmpegBin,
				$rendFilterStr, $sourceFilterStr, round($offset,4), $sampleStart);
			if($val>$prev) {
				$prev=$val;
				$shift=round($offset,4);
			}
		}
		KalturaLog::log("shift:$shift");
		return $shift;
	}
	
	/*****************************
	 * executePSNRonInterval
	 */
	function executePSNRonInterval($rendName, $sourceName, $ffmpegBin, $rendFilterStr, $sourceFilterStr, $offset, $sampleStart=0.001)
	{
		$sourceRealFilename  = kFile::realPath($sourceName);
		$rendRealFilename  = kFile::realPath($rendName);

		if($sampleStart==0)
			$sampleStart=0.001;		
		$cmdLine = "$ffmpegBin -ss $sampleStart";
		kBatchUtils::addReconnectParams("http", $rendRealFilename, $cmdLine);
		$cmdLine.= " -i \"$rendRealFilename\" -ss $sampleStart";
		kBatchUtils::addReconnectParams("http", $sourceRealFilename, $cmdLine);
		$cmdLine.= " -i \"$sourceRealFilename\" -lavfi \"";
		$cmdLine.= "[0:v]$rendFilterStr"."[rendition];";
		$cmdLine.= "[1:v]$sourceFilterStr"."[source];";
		$cmdLine.= "[rendition][source]psnr\" -an -f null - 2>&1";
		KalturaLog::log($cmdLine);

		$lastLine=exec($cmdLine , $outputArr, $rv);
		if($rv!=0) {
			KalturaLog::log(print_r($outputArr,1));
			KalturaLog::log("ERR:$rv");
			die;
		}
		KalturaLog::log(print_r($lastLine,1));
			$line = strstr($lastLine,"PSNR ");
			sscanf($line,"PSNR y:%s u:%s v:%s average:%s min:%s max:%s", $yVal, $uVal, $vVal, $avgVal, $minVal, $maxVal);
			$yVal = is_numeric($yVal)?	(float)$yVal: 100;
			$uVal = is_numeric($uVal)?	(float)$uVal: 100;
			$vVal = is_numeric($vVal)?	(float)$vVal: 100;
			$avgVal = is_numeric($avgVal)? (float)$avgVal: 100;
			$minVal = is_numeric($minVal)? (float)$minVal: 100;
			$maxVal = is_numeric($maxVal)? (float)$maxVal: 100;
		return $yVal;
	}
	
 	/*****************************
	 * 
	 */
	function getFFMpegVersion($ffmpegBin)
	{
			KalturaLog::log($ffmpegBin);
			$lastLine=exec("$ffmpegBin -version" , $outputArr, $rv);
			if($rv!=0) {
					KalturaLog::log("ERROR: failed to run $ffmpegBin binary.");
					return null;
			}
			$str = $strVer = null;
			sscanf($outputArr[0],"%s %s %s ",$str,$str,$strVer);
			KalturaLog::log("$strVer");
			return $strVer;
	}
				
	/********************
	 *
	 */
if(!isset($TEST_COMPARE_AS_LIB)) {
	function main($argv)
	{
		
		print_r(gethostname()."\n");
		$tm = microtime(true);
		print_r($tm."\n");

		$setup = new testCompareAppParamsData();
		KalturaLog::log(print_r($setup,1));

		if(count($argv)==1) {
			exit;
		}

		$setup = testAppParams::parseArgs($argv, $setup);
		if(!isset($setup->samplesCount) || $setup->samplesCount==0){
			$setup->duration=30;
		}
		KalturaLog::log(print_r($setup,1));

		setVmafBins($setup);
KalturaLog::log(print_r($setup,1));

//KFFMpegMediaParser::detectEmptyFrames("ffmpeg","ffprobe",$setup->file);
//die;
	$medPrsr = new KFFMpegMediaParser($setup->source);
	$fileData1=$medPrsr->getMediaInfo();
//die;
//		compareZZZ($setup->file, $setup->source, $setup);
//die;
		if(isset($setup->file) && isset($setup->file2)){
			compareFiles($setup->file, $setup->file2, $setup->source, $setup->source, $setup);
		}
		else if(isset($setup->source)){
KalturaLog::log("111");
			if(isset($setup->file)) {
KalturaLog::log("222");
				compareFileToSource($setup->file, $setup->source, $setup);
			}
			else if(isset($setup->file2)) {
				compareFileToSource($setup->file2, $setup->source, $setup);
			}
			else {
KalturaLog::log("ZZZ");
				return;
			}
		}
		
		die;
	}
}
	/********************
	 *
	 */
if(!isset($TEST_COMPARE_AS_LIB)) {
	main($argv);
	die;
}
