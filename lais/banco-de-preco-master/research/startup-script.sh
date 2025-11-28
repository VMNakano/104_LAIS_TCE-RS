#!/bin/bash

 jt -t monokai -N -kl -cursw 5 -cursc r -cellw 95% -T
# jt -t chesterish -T -N -kl -ofs 10 -tfs 11 -cellw 95%
echo " " >> /home/jovyan/custom.css.tmp
sed '0,/position: absolute/{/position: absolute/d;}' /home/jovyan/.jupyter/custom/custom.css >> /home/jovyan/custom.css.tmp
mv /home/jovyan/custom.css.tmp /home/jovyan/.jupyter/custom/custom.css
