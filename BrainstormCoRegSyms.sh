#!/bin/bash

############### BrainstormCoRegSyms.sh
### The following pipeline  creates symlinks for head surfaces and FLAIR anatomical files for BrainstormCoreg
# * Requirements: ssh access to bic MPN data set referred here as /MOUNT_MPN/
############### Alexandre Pastor-Bernier 2026
 
cd ~/MOUNT_MPN/MEG  

## Define specific list of strings
#items=("sub-MPN0000069" "sub-MPN0000095" "sub-MPN0000099" "sub-MPN0000102" "sub-MPN0000109" "sub-MPN0000110" "sub-MPN0000113" "sub-MPN0000121" "sub-MPN0000127" "sub-MPN0000134" "sub-MPN0000138" "sub-MPN0000142" "sub-MPN0000148" "sub-MPN0000149" "sub-MPN0000153" "sub-MPN0000154" "sub-MPN0000157" "sub-MPN0000167" "sub-MPN0000169" "sub-MPN0000173" "sub-MPN0000177" "sub-MPN0000180" "sub-MPN0000182" "sub-MPN0000190" "sub-MPN0000191" "sub-MPN0000205" "sub-MPN0000206" "sub-MPN0000207" "sub-MPN0000209" "sub-MPN0000213" "sub-MPN0000214" "sub-MPN0000217" "sub-MPN0000218" "sub-MPN0000219" "sub-MPN0000223" "sub-MPN0000224" "sub-MPN0000226" "sub-MPN0000227" "sub-MPN0000228" "sub-MPN0000231" "sub-MPN0000234" "sub-MPN0000236" "sub-MPN0000237" "sub-MPN0000240" "sub-MPN0000227" "sub-MPN0000228" "sub-MPN0000231" "sub-MPN0000234" "sub-MPN0000244" "sub-MPN0000248" "sub-MPN0000251" "sub-MPN0000252" "sub-MPN0000254" "sub-MPN0000255" "sub-MPN0000256" "sub-MPN0000258" "sub-MPN0000251" "sub-MPN0000252" "sub-MPN0000254")

#for sj in "${items[@]}"; do


cd ~/MOUNT_MPN/MEG  

for sj in ./sub-*;do

sid=$(echo "${sj}" | grep -Po 'sub-.{10}');
echo 'processing participant: '${sid}

for ssn in ${sj}/*;do      
       sso=$(basename ${ssn});
       echo 'This is session: ' ${sso} # MEG session

       
       # LINK SURFACES       
       # RELATIVE LINK HAVE TO CD IN DESTINATION DIR ALWAYS
     
       cd ~/MOUNT_MPN/       
       for dir in ~/MOUNT_MPN/MPN_QC/${sid}_Anonymized_*MPN1Scan2*;do
        sorg=$(basename ${dir})
       
       # Check if there is a surface ready
        if [ -d ${dir}/Anonymized_${sid}_ses-MPN1Scan2_FLAIR ]; then
         echo 'Working on:' ${dir}/Anonymized_${sid}_ses-MPN1Scan2_FLAIR
         sorg=$(basename ${dir})
       
         ## prepare to create symlink in function existent or replacement needed
         cd ~/MOUNT_MPN/MEG_PREP/BRAINSTORM_BIDS/derivatives/freesurfer/${sid}/${sso}/anat/
       
         if [ ! -L "flair_head.surf" ]; then     
         echo "Symlink is unexistent, creating"
         ln -s "../../../../../../../MPN_QC/${sorg}/Anonymized_${sid}_ses-MPN1Scan2_FLAIR/QC/head.surf" "flair_head.surf"
         elif [ -L "flair_head.surf" ]&&[ ! -e "flair_head.surf" ]; then
         echo "Symlink is broken, replacing"
         ln -sf "../../../../../../../MPN_QC/${sorg}/Anonymized_${sid}_ses-MPN1Scan2_FLAIR/QC/anat/head.surf" "flair_head.surf"
         fi
         cd ~/MOUNT_MPN/
        fi
              
       done
       
       ### LINK RAW FLAIR NIFTIES
       cd ~/MOUNT_MPN/MEG_PREP/BRAINSTORM_BIDS/${sid}/${sso}/anat/
       ln -sf "../../../../../CBRAIN_BIDS/${sid}/ses-MPN1Scan2/anat/${sid}_ses-MPN1Scan2_FLAIR.nii.gz" "${sid}"_"${sso}"_FLAIR.nii.gz
       ln -sf "../../../../../CBRAIN_BIDS/${sid}/ses-MPN1Scan2/anat/${sid}_ses-MPN1Scan2_FLAIR.json" "${sid}"_"${sso}"_FLAIR.json

done    
cd ~/MOUNT_MPN/MEG
done    
