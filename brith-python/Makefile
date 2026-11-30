# Rebuild the demo outputs with the Python tools (pip install -e . first).
# Everything is written under tmp/; nothing outside this directory is touched.

PASSAGE_NAME = Exodus.10.1-11
export ENCODING = CP
export DAGESHMODE = HEH_BCFT

ENCODE = brith-encode -e $(ENCODING) -m $(DAGESHMODE)
FETCH = brith-fetch
FIXTURES = tests/fixtures
BASE = $(ENCODING).$(DAGESHMODE)

PFILE = tmp/$(PASSAGE_NAME).utf8
OUTPUTS = tmp/$(PASSAGE_NAME).$(BASE).html \
          tmp/$(PASSAGE_NAME).$(BASE).brf \
          tmp/pangram.ashkenaz.$(BASE).html \
          tmp/pangram.ashkenaz.$(BASE).brf \
          tmp/summary.$(BASE).html

.PHONY: all test clean parshiot bo serve
all: $(OUTPUTS)

test:
	pytest

tmp:
	mkdir -p tmp

$(PFILE): | tmp
	$(FETCH) $(PASSAGE_NAME) > $@.tmp
	mv $@.tmp $@

tmp/%.$(BASE).brf: tmp/%.utf8
	$(ENCODE) -a $< > $@.tmp
	mv $@.tmp $@

tmp/pangram.ashkenaz.utf8: $(FIXTURES)/pangram.ashkenaz | tmp
	cp $< $@

# Parallel Hebrew/Braille page, as produced by the Perl make-html-with-brf.
tmp/%.$(BASE).html: tmp/%.utf8
	cat $(FIXTURES)/pre1.html > $@.tmp
	$(ENCODE) -w $< >> $@.tmp
	echo "<td>" >> $@.tmp
	$(ENCODE) --add-space -u --highlight-taamim $< >> $@.tmp
	echo "<br><a href='$*.$(BASE).brf' >Download BRF</a></div></td>" >> $@.tmp
	echo "</table>" >> $@.tmp
	cat $(FIXTURES)/post-script.html >> $@.tmp
	mv $@.tmp $@

tmp/summary.$(BASE).html: | tmp
	brith-summary -e $(ENCODING) -m $(DAGESHMODE) > $@.tmp
	mv $@.tmp $@

# Whole-parsha example driven by a manifest (copy of the Perl bo.manifest.json).
tmp/bo.utf8: bo.manifest.json | tmp
	$(FETCH) -j $< > $@.tmp
	mv $@.tmp $@
bo: tmp/bo.$(BASE).html tmp/bo.$(BASE).brf

# Regenerate the parsha list used by the web page.
parshiot: | tmp
	echo 'var parshiot = ' > tmp/parshiot.js.tmp
	brith-grabparshiot >> tmp/parshiot.js.tmp
	mv tmp/parshiot.js.tmp webapp/static/data/parshiot.js

serve:
	cd webapp && flask --app app run --debug --port 7080

clean:
	rm -rf tmp
