"use strict";

var currentResponse = {};

function stopSpinner(){
    $('.spinner-container').hide();
}

function showError(msg){
    stopSpinner();
    $('.display').hide();
    $('.error-box').text(msg || 'Something went wrong.').show();
}

function processServerDisplayResponse(obj){
    currentResponse = obj;
    stopSpinner();
    $('.error-box').hide();
    $('.display').show();
    $('.hebrew-col').html(currentResponse.hebrew);
    $('.braille-col').html(currentResponse.braille);
}

function errorFromXhr(jqxhr, fallback){
    var j = jqxhr && jqxhr.responseJSON;
    return (j && j.error) || fallback;
}

$(document).ready(function(){
    function clearOutput(){
	$('.hebrew-col').empty();
	$('.braille-col').empty();
	$('.display').hide();
	$('.error-box').hide();
	$('.spinner-container').show();
    }

    function highlightAndScroll(homeSide, highlightNotScroll){
	var thatPrefix = (homeSide == 'braille') ? 'tr-' : 'br-';
	return function(e){
	    var idnum = this.id.substr(3);
	    var theID = thatPrefix + idnum;
	    var $that = $('#' + theID);
	    if( highlightNotScroll){
		$that.addClass('highlight');
		$(this).addClass('highlight');
	    }
	    else if( $that.length ){
		$that[0].scrollIntoView();
	    }
	};
    }

    function setupMouseOverEvents(){
	$('.braille-col').on('mouseenter', '.br-word', highlightAndScroll('braille', true));
	$('.braille-col').on('click', '.br-word', highlightAndScroll('braille', false));
	$('.hebrew-col').on('mouseenter', '.tr-word', highlightAndScroll('hebrew', true));
	$('.hebrew-col').on('click', '.tr-word', highlightAndScroll('hebrew', false));
	$('.hebrew-col,.braille-col').on('mouseleave', '.br-word,.tr-word', function(e){
	    $('.highlight').removeClass('highlight');
	});
    }

    function setupFetchSefaria(){
	function fetchManifest(manifest){
	    clearOutput();
	    $.ajax({
		url: '/translate-sefaria',
		method: 'post',
		contentType: 'application/json',
		dataType: 'json',
		data: JSON.stringify({
		    manifest: manifest,
		    dageshMode: $('#dageshSelect').val()
		}),
		success: function(data){
		    processServerDisplayResponse(data);
		},
		error: function(jqxhr){
		    showError(errorFromXhr(jqxhr, 'Could not fetch the passage.'));
		}
	    });
	}

	function fetchUserSuppliedSpec(){
	    var ref = $('#sefaria-ref').val();
	    fetchManifest([{ "name": "ספריה", "passage": ref }]);
	}

	function loadParshiot(){
	    var $select = $('select#manifest-selector');
	    $.each(parshiot, function(i, elem){
		var $option = $('<option></option>');
		$option.text(elem.name + " - " + elem.hebrew);
		$option.val(i);
		$select.append($option);
	    });
	}

	$('.fetch-passage').click(fetchUserSuppliedSpec);
	$('input#sefaria-ref').keyup(function(e){
	    if( e.keyCode == 13){
		fetchUserSuppliedSpec();
	    }
	});

	loadParshiot();
	$('.fetch-manifest').click(function(){
	    var parsha = parshiot[$('select#manifest-selector').val()];
	    fetchManifest(parsha.manifest);
	});
    }

    function setupUpload(){
	$('#activateFileUpload').click(function(e){
	    e.preventDefault();
	    $('#uploader').show(300);
	    $('#activateFileUpload').hide(200);
	});

	$('.upload-file').click(function(){
	    var file = $('#upload-file')[0].files[0];
	    if( !file){
		showError('Please choose a file first.');
		return;
	    }
	    var form = new FormData();
	    form.append('file', file);
	    form.append('name', file.name);
	    form.append('dageshMode', $('#dageshSelect').val());
	    clearOutput();
	    $.ajax({
		url: '/translate-file',
		method: 'post',
		data: form,
		processData: false,
		contentType: false,
		dataType: 'json',
		success: function(data){
		    processServerDisplayResponse(data);
		},
		error: function(jqxhr){
		    showError(errorFromXhr(jqxhr, 'Could not transcode the file.'));
		}
	    });
	});
    }

    function setupDownload(){
	$('.download-brf').click(function(){
	    if( !currentResponse.brf){
		return;
	    }
	    var blob = new Blob([currentResponse.brf], {type: 'text/plain;charset=utf-8'});
	    var url = URL.createObjectURL(blob);
	    var a = document.createElement('a');
	    a.href = url;
	    a.download = currentResponse.filename || 'output.brf';
	    document.body.appendChild(a);
	    a.click();
	    document.body.removeChild(a);
	    setTimeout(function(){ URL.revokeObjectURL(url); }, 1000);
	});
    }

    setupMouseOverEvents();
    setupFetchSefaria();
    setupUpload();
    setupDownload();
});
