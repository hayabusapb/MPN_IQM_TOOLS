#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov  6 08:30:31 2026

@author: hayabusa
"""
import argparse
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import json
import os
import glob
import re
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import mplcursors
import matplotlib.backends.backend_pdf


## cursor does not work well because it is invoked on subplots ::: Try different alternative 

def on_add(sel):
    # Get the index of the hovered point
    idx = sel.index
    
    #sel.annotation.set_text(f"{match[idx]}\n(x: {x[idx]})") # Need the ID of the DOT !!! 
    sel.annotation.get_bbox_patch().set(fc="green", alpha=0.6)
    #match=subset["ID"]

def find_files_with_strings(directory_path, file_pattern):
    """
    Finds files matching a glob pattern in a directory and subdirectories 
    that contain any of the given search strings.

    :param directory_path: The root directory to start searching from.
    :param file_pattern: The glob pattern for files (e.g., "*.txt", "*.log").
    :param search_strings: A list of strings to search for within the files.
    :return: A list of file paths where at least one string match was found.
    """
    found_files = []
    # Use "**" to match any files and zero or more directories/subdirectories recursively
    # and set recursive=True
    search_pattern = os.path.join(directory_path, "**", file_pattern)
    files = glob.glob(search_pattern, recursive=True)
    

    print(files)
    return files
### Fetch information from Designer Reports:
    
def main():

# Parse CLI arguments

    parser = argparse.ArgumentParser(prog='designer_inspect.py', 
    description="Inspect Designer for individual json file compare to population and append to it")
    parser.add_argument('--gdata', required=True, help="Path of the Designer study's group that contains all single subjects") 
    parser.add_argument('--sdata', required=False, help="Path to the Designer study's individual subject json")
    parser.add_argument('--output', required=True, help="output path for visulatizations")  

    args = parser.parse_args()
    print(args.gdata,  args.sdata, args.output)
    
# Gathers info from pop-path
    datag_list = []
    bn=os.path.basename(args.sdata)
    mpop=re.sub(r'sub-MPN.{7}_Designer','*',bn)
    matching_files = find_files_with_strings(args.gdata, mpop)

# Gathers info from single subject json
    data_list = []
    mfile=args.sdata
    basename = os.path.basename(mfile)[:-5]  # removing .json extension  
    print(f"we are getting this {mfile}")
    mpop=re.sub(r'sub-MPN.{7}_Designer','^.*',basename)
    prefix="sub-MPN"
    args.subject = re.search(rf"^({prefix}[^_]*)", basename).group()
    args.modality = re.search(r'[^_]+$', mpop).group()
    
    for file in matching_files:
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                
                
                # Ensure data is not empty and is a dictionary/list
                if not data:
                    print(f"Skipping empty file: {file}")
                    continue
                
                filtered_dict = {k: v for k, v in data.items() if not isinstance(v, (str, dict)) and type(v) is not bool}
                keys_to_remove = {'data_protocol', 'data_unique_pes'}

                # Create a new dictionary without the specified keys
                filtered_dict2 = {k: v for k, v in filtered_dict.items() if k not in keys_to_remove}


                new_dict = {}

                for key, value in filtered_dict2.items():
                    if isinstance(value, list):
                        for index, item in enumerate(value):
                            # Check for int/float, while ignoring booleans (since True/False are technically ints in Python)
                            if isinstance(item, (int, float)) and not isinstance(item, bool):
                                new_dict[f"{key}_{index}"] = item
                            else:
                                    new_dict[key] = value
                    if isinstance(value, (int, float)):
                                    new_dict[key] = value                
                    
                    
                
                # Assuming JSON structure: {"variable1": [...], "variable2": [...]}
                df_temp = pd.DataFrame([new_dict]) # wrap dictionary into a list
                df_temp['bids_name'] = os.path.basename(file) # Label data source
                datag_list.append(df_temp)
                
        except (json.JSONDecodeError, OSError) as e:
            print(f"Skipping invalid/missing JSON file {file}: {e}")
            continue
        
    features = pd.concat(datag_list, ignore_index=True)

    features = features.set_index('bids_name')
    
    features.rename(columns={'qc_params_avg_0': 'avg_x_translation', 'qc_params_avg_1': 'avg_y_translation', 'qc_params_avg_2': 'avg_z_translation', 'qc_params_avg_3' : 'avg_x_rotation_rad', 'qc_params_avg_4' : 'avg_y_rotation_rad', 'qc_params_avg_5' : 'avg_z_rotation_rad', 'qc_params_avg_6' : 'std_Dev_EC_x', 'qc_params_avg_7' : 'std_Dev_EC_y', 'qc_params_avg_8' : 'std_Dev_EC_z'}, inplace=True)

    features['avg_x_rotation_deg'] = np.degrees(features['avg_x_rotation_rad'])
    features['avg_y_rotation_deg'] = np.degrees(features['avg_y_rotation_rad'])
    features['avg_z_rotation_deg'] = np.degrees(features['avg_z_rotation_rad'])
    features.drop(columns=['avg_x_rotation_rad', 'avg_y_rotation_rad','avg_z_rotation_rad'], inplace=True)
    features = features.select_dtypes(include=[np.number]).dropna(axis=1)
    
    variables = features.columns.tolist()
    #### EXPORT
    #features.to_excel('DESIGNER_IQM_RAW_CBRAIN.xlsx', index=True)
    
    filtered_df = features.transpose()
    filtered_df.index.name = 'IQM'

    # 4. Melt to long-form (necessary for Seaborn) 
    df_melted = filtered_df.reset_index().melt(id_vars=['IQM'], var_name='Bids_name', value_name='Value')
    
     # Standardize features (Crucial for PCA)
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)
    scaled_df = pd.DataFrame(scaled_features, columns=features.columns)
    scaled_df.index=features.index
    # EXPORT
    #scaled_df.to_excel('DESIGNER_IQM_STANDARD.xlsx', index=True)
     # Fit PCA
    pca = PCA(n_components=4) # Inspect the top 5 principal components
    principal_components = pca.fit_transform(scaled_features)
    pca_df = pd.DataFrame(data=principal_components, columns=["PC1", "PC2","PC3", "PC4"]) # principal component axis units

     # Extract feature loadings to see which IQMs characterize each component
    loadings = pd.DataFrame(pca.components_.T,columns=[f'PC{i+1}' for i in range(4)], index=features.columns)
    modality=args.modality
     
     # Display top 5 metrics characterizing PC1, PC2, PC3
    print(f"--- Top features for {modality} PC1 ---")        
    print(loadings['PC1'].abs().sort_values(ascending=False).head(4)) # Consider printing ALL the loadings and do plot like in figure (No thresholding)
       # this results in the score of that PCA
    print(f"\n--- Top features for {modality} PC2 ---")
    print(loadings['PC2'].abs().sort_values(ascending=False).head(4))
    
    print(f"--- Top features for {modality} PC3 ---")
    print(loadings['PC3'].abs().sort_values(ascending=False).head(4))

    print(f"\n--- Top features for {modality} PC4 ---")
    print(loadings['PC4'].abs().sort_values(ascending=False).head(4))

    # SHOULD KEEP INDEX OF PCA1 sorting FOR ALL OTHER COMPONENTS 2-4, THEN DO AVERAGE LOADING COLUMN FOR GLOBAL INDEX
    sorted_loadings = loadings.reindex(loadings['PC1'].sort_values(ascending=False).index)
    exp_var = pca.explained_variance_ratio_ / np.sum(pca.explained_variance_ratio_)
    gindex = sorted_loadings.multiply(exp_var,axis=1) # equivalent dot product
    sorted_loadings['WT']=gindex.sum(axis=1)
    gindex_loadings = sorted_loadings.reindex(sorted_loadings['WT'].sort_values(ascending=False).index)
    
    ### mmmm ##
    # adding weights squares adds to 1 (cause this is 1std obviously), so normalized dot product gives a weighted average of each feature across the main components
    # Sorting by it indicates which are the main features and the categories they belong to
    # Print explained variance
    print(f"\nExplained variance per component: {pca.explained_variance_ratio_}") # PC1-3 explain ~60% variance
    # First 2 components explained variance
    print(f"\nExplained variance for PC1 and PC2:{pca.explained_variance_ratio_[0]+pca.explained_variance_ratio_[1]}") 
     
     # Plot the scree plot
     # Add labels and variance explanation ratios
    
    plt.figure(figsize=(8, 5))     
    plt.plot(range(1, len(exp_var) + 1), exp_var, "o-", linewidth=2, color="k")
    plt.title("Scree Plot of Designer IQMs")
    plt.xlabel("Principal Component")
    plt.ylabel("Explained Variance (%)")
    plt.grid(True)
    plt.draw
    plt.savefig(rf"{args.output}/{args.subject}_{args.modality}_Scree_Plot.pdf", bbox_inches='tight')
    plt.pause(1)
     
     # Plot the first two principal components
    plt.figure(figsize=(8, 6))
    plt.scatter(pca_df["PC1"], pca_df["PC2"], alpha=0.7, linewidth=0.5)
    plt.xlabel(f"Principal Component 1 ({exp_var[0]:.2f}% Variance)")
    plt.ylabel(f"Principal Component 2 ({exp_var[1]:.2f}% Variance)")
    plt.title("PCA of MRIQC Image Quality Metrics (IQMs)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.draw()
    plt.savefig(rf"{args.output}/{args.subject}_{args.modality}_PC1vsPC2.pdf", bbox_inches='tight')
    plt.pause(1)  
    
    
        
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 16))
    # plot heat map of components
    nfeats=features.shape[1]
    sns.heatmap(
    sorted_loadings,
    ax=ax1,
    annot=False, 
    cmap="coolwarm", 
    vmin=-1, 
    vmax=1, 
    center=0,
    yticklabels=True,
    cbar=True,
    linewidths=0.1,
    cbar_kws={'label': 'Loading Weight'})
    ax1.set_title("PCA Feature Loadings Sorted by PC1 Magnitude", fontsize=12, pad=15)
    ax1.set_xlabel("Features", fontsize=12)
    ax1.set_ylabel("Principal Components", fontsize=12)
    ax1.set_xticklabels(ax1.get_xticklabels(), rotation=45, ha='right')
    
    import matplotlib.patches as patches
    # 3. Iterate through rows to find and highlight the max value
    for col_idx, col_name in enumerate(sorted_loadings.columns):
    # Find the row index label of the maximum value in this column
        max_row_label = sorted_loadings[col_name].idxmax()
    
    # Get the integer position of that row label
        row_idx = sorted_loadings.index.get_loc(max_row_label)
    
    # Add a bounding rectangle around the maximum cell
    # Note: Matplotlib coordinates: x matches column index, y matches row index
        ax1.add_patch(
            patches.Rectangle(
                (col_idx, row_idx),   # (x, y) starting corner of the cell
                1, 1,                 # Width and height of the rectangle (1 cell)
                fill=False, 
                edgecolor='lime',      # Color of the highlight border
                lw=3,                 # Thickness of the border
                clip_on=False         # Prevents clipping at the edges of the heatmap
                )
            )
    
    
    sns.heatmap(
    gindex_loadings, 
    ax=ax2,
    annot=False, 
    cmap="coolwarm", 
    center=0,
    yticklabels=True,
    linewidths=0.1,
    cbar_kws={'label': 'Loading Weight'})
    ax2.set_title("PCA Feature Loadings Sorted by Weighted PCA Average", fontsize=12, pad=15)
    ax2.set_xlabel("Features", fontsize=12)
    ax2.set_ylabel("Principal Components", fontsize=12)
    ax2.set_xticklabels(ax1.get_xticklabels(), rotation=45, ha='right')
    
    for col_idx, col_name in enumerate(gindex_loadings.columns):
    # Find the row index label of the maximum value in this column
        max_row_label = gindex_loadings[col_name].idxmax()
    
    # Get the integer position of that row label
        row_idx = gindex_loadings.index.get_loc(max_row_label)
    
    # Add a bounding rectangle around the maximum cell
    # Note: Matplotlib coordinates: x matches column index, y matches row index
        ax2.add_patch(
            patches.Rectangle(
                (col_idx, row_idx),   # (x, y) starting corner of the cell
                1, 1,                 # Width and height of the rectangle (1 cell)
                fill=False, 
                edgecolor='lime',      # Color of the highlight border
                lw=3,                 # Thickness of the border
                clip_on=False         # Prevents clipping at the edges of the heatmap
                )
            )
        
    plt.tight_layout()
    plt.subplots_adjust(wspace=1)
    plt.draw()
    
    fig.savefig(rf"{args.output}/{args.subject}_{args.modality}_PC1vsPC2RANKING2.pdf", bbox_inches='tight')
    
    with open(mfile, 'r') as f:
            data = json.load(f)
            
            filtered_dictU = {k: v for k, v in data.items() if not isinstance(v, (str, dict)) and type(v) is not bool}
            keys_to_remove = {'data_protocol', 'data_unique_pes'}

            # Create a new dictionary without the specified keys
            filtered_dict2U = {k: v for k, v in filtered_dictU.items() if k not in keys_to_remove}


            new_dictU = {}

            for key, value in filtered_dict2U.items():
                if isinstance(value, list):
                    for index, item in enumerate(value):
                        # Check for int/float, while ignoring booleans (since True/False are technically ints in Python)
                        if isinstance(item, (int, float)) and not isinstance(item, bool):
                            new_dictU[f"{key}_{index}"] = item
                        else:
                                new_dictU[key] = value
                if isinstance(value, (int, float)):
                    new_dictU[key] = value 
                
            
            # Assuming JSON structure: {"variable1": [...], "variable2": [...]}
            df_temp = pd.DataFrame([new_dictU]) # wrap dictionary into a list
            df_temp['source'] = os.path.basename(file) # Label data source
            data_list.append(df_temp)    
            df_all = pd.concat(data_list, ignore_index=True)
            df_all.rename(columns={'qc_params_avg_0': 'avg_x_translation', 'qc_params_avg_1': 'avg_y_translation', 'qc_params_avg_2': 'avg_z_translation', 'qc_params_avg_3' : 'avg_x_rotation_rad', 'qc_params_avg_4' : 'avg_y_rotation_rad', 'qc_params_avg_5' : 'avg_z_rotation_rad', 'qc_params_avg_6' : 'std_Dev_EC_x', 'qc_params_avg_7' : 'std_Dev_EC_y', 'qc_params_avg_8' : 'std_Dev_EC_z'}, inplace=True)
            df_all['avg_x_rotation_deg'] = np.degrees(df_all['avg_x_rotation_rad'])
            df_all['avg_y_rotation_deg'] = np.degrees(df_all['avg_y_rotation_rad'])
            df_all['avg_z_rotation_deg'] = np.degrees(df_all['avg_z_rotation_rad'])
            df_all.drop(columns=['avg_x_rotation_rad', 'avg_y_rotation_rad','avg_z_rotation_rad'], inplace=True)
################################            
    df_melted_NONU = df_all.melt(id_vars=['source'], value_vars=variables, var_name='IQM', value_name='Value') 
    df_melted_SINGLE = df_melted_NONU.drop_duplicates(subset=['IQM'])
          
    # Does Plotting of Pop. IQMs
    n_cols=3
    n_rows=3
    interval_length = 9
    num_intervals = 5

    # Extract 3 consecutive intervals using list slicing and enumerate
    intervals = [variables[i : i + interval_length] for i in range(0, num_intervals * interval_length, interval_length)]


    for j,varj in enumerate(intervals):

      fig, axes = plt.subplots(n_rows, n_cols, figsize=(n_cols*4, n_rows*3))
      sns.set(font_scale=1)
      axes = axes.flatten()
    
      for i, var in enumerate(varj):
      # POP
       subset = df_melted[df_melted['IQM'] == var]
       # below determines the tag on hovering cursor, 2st line shortened
       #subset["ID"] = subset["Bids_name"].str.extract(r'(\d{4})_ses')
       subset.loc[:,["ID"]] = subset.loc[:,["Bids_name"]]
       sns.violinplot(data=subset, x='Value', fill=True, ax=axes[i], color="skyblue")
       sns.boxplot(data=subset, x='Value', fill=True, linewidth=1.5, linecolor="red", medianprops={"color": "r", "linewidth": 2},boxprops={"facecolor": "pink","linewidth": 1.5}, flierprops={"marker": "o", "markeredgecolor": "k", "markerfacecolor": "y", "markersize": 8},  ax=axes[i])
       sns.stripplot(data=subset, x='Value', linewidth=1.5, color="red", edgecolor="r",  ax=axes[i])
      
       try:
        print("Displaying Outlier stats") 
        subset.loc[:,["Value"]] = subset.loc[:,["Value"]].astype(float)
        q1 = subset["Value"].quantile(0.25)
        q3 = subset["Value"].quantile(0.75)
        iqr = q3 - q1

        # 3. Define outlier boundaries
        lower_bound = q1 - 1.5 * iqr # ~3std, Tukey
        upper_bound = q3 + 1.5 * iqr

        # 4. Identify outliers
        outliers = []
        outliers = subset[(subset["Value"]< lower_bound) | (subset["Value"] > upper_bound)]

        # 5. Quantify the percentage
        total_points = len(subset["Value"])
        num_outliers = len(outliers)
        percentage_outliers = (num_outliers / total_points) * 100

        print(f"Total Data Points in {var}: {total_points}")
        print(f"Number of Outliers in {var}: {num_outliers}")
        print(f"Percentage of Outliers in {var}: {percentage_outliers:.2f}%")
      
       # Apply the flag per category group
       # sns.stripplot(data=outliers, x='Value', linewidth=1.5, color="yellow", edgecolor="y",  ax=axes[i])
       except ValueError:
        print("Insufficient data for estimates")
       
       # SINGLE
       subset2 = df_melted_SINGLE[df_melted_SINGLE['IQM'] == var]
       subset2.loc[:,["Value"]] = pd.to_numeric(subset2["Value"], errors='coerce')
       #sns.stripplot(data=subset2, x='Value', linewidth=3.5, color="green", edgecolor="green",  ax=axes[i]) #Already above
       var2=var.replace('_', '\\_')
       axes[i].set_title(f'$\\bf{{{var2}}}$ in {total_points} subs. & ({num_outliers}){percentage_outliers:.2f}% out.',fontsize=10)
       axes[i].tick_params(axis='x', labelsize=10)
       axes[i].tick_params(axis='y', labelsize=10)
       cursor = mplcursors.cursor(axes[i],hover=True)
       # after fixing iloc we have sel.index giving nan (?!)
       cursor.connect("add", lambda sel: sel.annotation.set_text(subset["ID"].iloc[int(sel.index)]))
       
       
      fig.suptitle(basename, fontsize=14)
      plt.rcParams['text.usetex'] = False
      plt.subplots_adjust(wspace=0.1, hspace=0.5)
      plt.draw()
      
      #args.output
      plt.savefig(rf"{args.output}/{args.subject}_{args.modality}_plot_iteration_{j}.pdf", bbox_inches='tight')
      plt.pause(1)
    plt.show()    

if __name__ == '__main__':
    main()


#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov  6 08:30:31 2026

@author: hayabusa
"""
import argparse
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import json
import os
import glob
import re
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import mplcursors
import matplotlib.backends.backend_pdf


## cursor does not work well because it is invoked on subplots ::: Try different alternative 

def on_add(sel):
    # Get the index of the hovered point
    idx = sel.index
    
    #sel.annotation.set_text(f"{match[idx]}\n(x: {x[idx]})") # Need the ID of the DOT !!! 
    sel.annotation.get_bbox_patch().set(fc="green", alpha=0.6)
    #match=subset["ID"]

def find_files_with_strings(directory_path, file_pattern):
    """
    Finds files matching a glob pattern in a directory and subdirectories 
    that contain any of the given search strings.

    :param directory_path: The root directory to start searching from.
    :param file_pattern: The glob pattern for files (e.g., "*.txt", "*.log").
    :param search_strings: A list of strings to search for within the files.
    :return: A list of file paths where at least one string match was found.
    """
    found_files = []
    # Use "**" to match any files and zero or more directories/subdirectories recursively
    # and set recursive=True
    search_pattern = os.path.join(directory_path, "**", file_pattern)
    files = glob.glob(search_pattern, recursive=True)
    

    print(files)
    return files
### Fetch information from Designer Reports:
    
def main():

# Parse CLI arguments

    parser = argparse.ArgumentParser(prog='designer_inspect.py', 
    description="Inspect Designer for individual json file compare to population and append to it")
    parser.add_argument('--gdata', required=True, help="Path of the Designer study's group that contains all single subjects") 
    parser.add_argument('--sdata', required=False, help="Path to the Designer study's individual subject json")
    parser.add_argument('--output', required=True, help="output path for visulatizations")  

    args = parser.parse_args()
    print(args.gdata,  args.sdata, args.output)
    
# Gathers info from pop-path
    datag_list = []
    bn=os.path.basename(args.sdata)
    mpop=re.sub(r'sub-MPN.{7}_Designer','*',bn)
    matching_files = find_files_with_strings(args.gdata, mpop)

# Gathers info from single subject json
    data_list = []
    mfile=args.sdata
    basename = os.path.basename(mfile)[:-5]  # removing .json extension  
    print(f"we are getting this {mfile}")
    mpop=re.sub(r'sub-MPN.{7}_Designer','^.*',basename)
    prefix="sub-MPN"
    args.subject = re.search(rf"^({prefix}[^_]*)", basename).group()
    args.modality = re.search(r'[^_]+$', mpop).group()
    
    for file in matching_files:
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                
                
                # Ensure data is not empty and is a dictionary/list
                if not data:
                    print(f"Skipping empty file: {file}")
                    continue
                
                filtered_dict = {k: v for k, v in data.items() if not isinstance(v, (str, dict)) and type(v) is not bool}
                keys_to_remove = {'data_protocol', 'data_unique_pes'}

                # Create a new dictionary without the specified keys
                filtered_dict2 = {k: v for k, v in filtered_dict.items() if k not in keys_to_remove}


                new_dict = {}

                for key, value in filtered_dict2.items():
                    if isinstance(value, list):
                        for index, item in enumerate(value):
                            # Check for int/float, while ignoring booleans (since True/False are technically ints in Python)
                            if isinstance(item, (int, float)) and not isinstance(item, bool):
                                new_dict[f"{key}_{index}"] = item
                            else:
                                    new_dict[key] = value
                    if isinstance(value, (int, float)):
                                    new_dict[key] = value                
                    
                    
                
                # Assuming JSON structure: {"variable1": [...], "variable2": [...]}
                df_temp = pd.DataFrame([new_dict]) # wrap dictionary into a list
                df_temp['bids_name'] = os.path.basename(file) # Label data source
                datag_list.append(df_temp)
                
        except (json.JSONDecodeError, OSError) as e:
            print(f"Skipping invalid/missing JSON file {file}: {e}")
            continue
        
    features = pd.concat(datag_list, ignore_index=True)

    features = features.set_index('bids_name')
    
    features.rename(columns={'qc_params_avg_0': 'avg_x_translation', 'qc_params_avg_1': 'avg_y_translation', 'qc_params_avg_2': 'avg_z_translation', 'qc_params_avg_3' : 'avg_x_rotation_rad', 'qc_params_avg_4' : 'avg_y_rotation_rad', 'qc_params_avg_5' : 'avg_z_rotation_rad', 'qc_params_avg_6' : 'std_Dev_EC_x', 'qc_params_avg_7' : 'std_Dev_EC_y', 'qc_params_avg_8' : 'std_Dev_EC_z'}, inplace=True)

    features['avg_x_rotation_deg'] = np.degrees(features['avg_x_rotation_rad'])
    features['avg_y_rotation_deg'] = np.degrees(features['avg_y_rotation_rad'])
    features['avg_z_rotation_deg'] = np.degrees(features['avg_z_rotation_rad'])
    features.drop(columns=['avg_x_rotation_rad', 'avg_y_rotation_rad','avg_z_rotation_rad'], inplace=True)
    features = features.select_dtypes(include=[np.number]).dropna(axis=1)
    
    variables = features.columns.tolist()
    #### EXPORT
    #features.to_excel('DESIGNER_IQM_RAW_CBRAIN.xlsx', index=True)
    
    filtered_df = features.transpose()
    filtered_df.index.name = 'IQM'

    # 4. Melt to long-form (necessary for Seaborn) 
    df_melted = filtered_df.reset_index().melt(id_vars=['IQM'], var_name='Bids_name', value_name='Value')
    
     # Standardize features (Crucial for PCA)
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)
    scaled_df = pd.DataFrame(scaled_features, columns=features.columns)
    scaled_df.index=features.index
    # EXPORT
    #scaled_df.to_excel('DESIGNER_IQM_STANDARD.xlsx', index=True)
     # Fit PCA
    pca = PCA(n_components=4) # Inspect the top 5 principal components
    principal_components = pca.fit_transform(scaled_features)
    pca_df = pd.DataFrame(data=principal_components, columns=["PC1", "PC2","PC3", "PC4"]) # principal component axis units

     # Extract feature loadings to see which IQMs characterize each component
    loadings = pd.DataFrame(pca.components_.T,columns=[f'PC{i+1}' for i in range(4)], index=features.columns)
    modality=args.modality
     
     # Display top 5 metrics characterizing PC1, PC2, PC3
    print(f"--- Top features for {modality} PC1 ---")        
    print(loadings['PC1'].abs().sort_values(ascending=False).head(4)) # Consider printing ALL the loadings and do plot like in figure (No thresholding)
       # this results in the score of that PCA
    print(f"\n--- Top features for {modality} PC2 ---")
    print(loadings['PC2'].abs().sort_values(ascending=False).head(4))
    
    print(f"--- Top features for {modality} PC3 ---")
    print(loadings['PC3'].abs().sort_values(ascending=False).head(4))

    print(f"\n--- Top features for {modality} PC4 ---")
    print(loadings['PC4'].abs().sort_values(ascending=False).head(4))

    # SHOULD KEEP INDEX OF PCA1 sorting FOR ALL OTHER COMPONENTS 2-4, THEN DO AVERAGE LOADING COLUMN FOR GLOBAL INDEX
    sorted_loadings = loadings.reindex(loadings['PC1'].sort_values(ascending=False).index)
    exp_var = pca.explained_variance_ratio_ / np.sum(pca.explained_variance_ratio_)
    gindex = sorted_loadings.multiply(exp_var,axis=1) # equivalent dot product
    sorted_loadings['WT']=gindex.sum(axis=1)
    gindex_loadings = sorted_loadings.reindex(sorted_loadings['WT'].sort_values(ascending=False).index)
    
    ### mmmm ##
    # adding weights squares adds to 1 (cause this is 1std obviously), so normalized dot product gives a weighted average of each feature across the main components
    # Sorting by it indicates which are the main features and the categories they belong to
    # Print explained variance
    print(f"\nExplained variance per component: {pca.explained_variance_ratio_}") # PC1-3 explain ~60% variance
    # First 2 components explained variance
    print(f"\nExplained variance for PC1 and PC2:{pca.explained_variance_ratio_[0]+pca.explained_variance_ratio_[1]}") 
     
     # Plot the scree plot
     # Add labels and variance explanation ratios
    
    plt.figure(figsize=(8, 5))     
    plt.plot(range(1, len(exp_var) + 1), exp_var, "o-", linewidth=2, color="k")
    plt.title("Scree Plot of Designer IQMs")
    plt.xlabel("Principal Component")
    plt.ylabel("Explained Variance (%)")
    plt.grid(True)
    plt.draw
    plt.savefig(rf"{args.output}/{args.subject}_{args.modality}_Scree_Plot.pdf", bbox_inches='tight')
    plt.pause(1)
     
     # Plot the first two principal components
    plt.figure(figsize=(8, 6))
    plt.scatter(pca_df["PC1"], pca_df["PC2"], alpha=0.7, linewidth=0.5)
    plt.xlabel(f"Principal Component 1 ({exp_var[0]:.2f}% Variance)")
    plt.ylabel(f"Principal Component 2 ({exp_var[1]:.2f}% Variance)")
    plt.title("PCA of MRIQC Image Quality Metrics (IQMs)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.draw()
    plt.savefig(rf"{args.output}/{args.subject}_{args.modality}_PC1vsPC2.pdf", bbox_inches='tight')
    plt.pause(1)  
    
    
        
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 16))
    # plot heat map of components
    nfeats=features.shape[1]
    sns.heatmap(
    sorted_loadings,
    ax=ax1,
    annot=False, 
    cmap="coolwarm", 
    vmin=-1, 
    vmax=1, 
    center=0,
    yticklabels=True,
    cbar=True,
    linewidths=0.1,
    cbar_kws={'label': 'Loading Weight'})
    ax1.set_title("PCA Feature Loadings Sorted by PC1 Magnitude", fontsize=12, pad=15)
    ax1.set_xlabel("Features", fontsize=12)
    ax1.set_ylabel("Principal Components", fontsize=12)
    ax1.set_xticklabels(ax1.get_xticklabels(), rotation=45, ha='right')
    
    import matplotlib.patches as patches
    # 3. Iterate through rows to find and highlight the max value
    for col_idx, col_name in enumerate(sorted_loadings.columns):
    # Find the row index label of the maximum value in this column
        max_row_label = sorted_loadings[col_name].idxmax()
    
    # Get the integer position of that row label
        row_idx = sorted_loadings.index.get_loc(max_row_label)
    
    # Add a bounding rectangle around the maximum cell
    # Note: Matplotlib coordinates: x matches column index, y matches row index
        ax1.add_patch(
            patches.Rectangle(
                (col_idx, row_idx),   # (x, y) starting corner of the cell
                1, 1,                 # Width and height of the rectangle (1 cell)
                fill=False, 
                edgecolor='lime',      # Color of the highlight border
                lw=3,                 # Thickness of the border
                clip_on=False         # Prevents clipping at the edges of the heatmap
                )
            )
    
    
    sns.heatmap(
    gindex_loadings, 
    ax=ax2,
    annot=False, 
    cmap="coolwarm", 
    center=0,
    yticklabels=True,
    linewidths=0.1,
    cbar_kws={'label': 'Loading Weight'})
    ax2.set_title("PCA Feature Loadings Sorted by Weighted PCA Average", fontsize=12, pad=15)
    ax2.set_xlabel("Features", fontsize=12)
    ax2.set_ylabel("Principal Components", fontsize=12)
    ax2.set_xticklabels(ax1.get_xticklabels(), rotation=45, ha='right')
    
    for col_idx, col_name in enumerate(gindex_loadings.columns):
    # Find the row index label of the maximum value in this column
        max_row_label = gindex_loadings[col_name].idxmax()
    
    # Get the integer position of that row label
        row_idx = gindex_loadings.index.get_loc(max_row_label)
    
    # Add a bounding rectangle around the maximum cell
    # Note: Matplotlib coordinates: x matches column index, y matches row index
        ax2.add_patch(
            patches.Rectangle(
                (col_idx, row_idx),   # (x, y) starting corner of the cell
                1, 1,                 # Width and height of the rectangle (1 cell)
                fill=False, 
                edgecolor='lime',      # Color of the highlight border
                lw=3,                 # Thickness of the border
                clip_on=False         # Prevents clipping at the edges of the heatmap
                )
            )
        
    plt.tight_layout()
    plt.subplots_adjust(wspace=1)
    plt.draw()
    
    fig.savefig(rf"{args.output}/{args.subject}_{args.modality}_PC1vsPC2RANKING2.pdf", bbox_inches='tight')
    
    with open(mfile, 'r') as f:
            data = json.load(f)
            
            filtered_dictU = {k: v for k, v in data.items() if not isinstance(v, (str, dict)) and type(v) is not bool}
            keys_to_remove = {'data_protocol', 'data_unique_pes'}

            # Create a new dictionary without the specified keys
            filtered_dict2U = {k: v for k, v in filtered_dictU.items() if k not in keys_to_remove}


            new_dictU = {}

            for key, value in filtered_dict2U.items():
                if isinstance(value, list):
                    for index, item in enumerate(value):
                        # Check for int/float, while ignoring booleans (since True/False are technically ints in Python)
                        if isinstance(item, (int, float)) and not isinstance(item, bool):
                            new_dictU[f"{key}_{index}"] = item
                        else:
                                new_dictU[key] = value
                if isinstance(value, (int, float)):
                    new_dictU[key] = value 
                
            
            # Assuming JSON structure: {"variable1": [...], "variable2": [...]}
            df_temp = pd.DataFrame([new_dictU]) # wrap dictionary into a list
            df_temp['source'] = os.path.basename(file) # Label data source
            data_list.append(df_temp)    
            df_all = pd.concat(data_list, ignore_index=True)
            df_all.rename(columns={'qc_params_avg_0': 'avg_x_translation', 'qc_params_avg_1': 'avg_y_translation', 'qc_params_avg_2': 'avg_z_translation', 'qc_params_avg_3' : 'avg_x_rotation_rad', 'qc_params_avg_4' : 'avg_y_rotation_rad', 'qc_params_avg_5' : 'avg_z_rotation_rad', 'qc_params_avg_6' : 'std_Dev_EC_x', 'qc_params_avg_7' : 'std_Dev_EC_y', 'qc_params_avg_8' : 'std_Dev_EC_z'}, inplace=True)
            df_all['avg_x_rotation_deg'] = np.degrees(df_all['avg_x_rotation_rad'])
            df_all['avg_y_rotation_deg'] = np.degrees(df_all['avg_y_rotation_rad'])
            df_all['avg_z_rotation_deg'] = np.degrees(df_all['avg_z_rotation_rad'])
            df_all.drop(columns=['avg_x_rotation_rad', 'avg_y_rotation_rad','avg_z_rotation_rad'], inplace=True)
################################            
    df_melted_NONU = df_all.melt(id_vars=['source'], value_vars=variables, var_name='IQM', value_name='Value') 
    df_melted_SINGLE = df_melted_NONU.drop_duplicates(subset=['IQM'])
          
    # Does Plotting of Pop. IQMs
    n_cols=3
    n_rows=3
    interval_length = 9
    num_intervals = 5

    # Extract 3 consecutive intervals using list slicing and enumerate
    intervals = [variables[i : i + interval_length] for i in range(0, num_intervals * interval_length, interval_length)]


    for j,varj in enumerate(intervals):

      fig, axes = plt.subplots(n_rows, n_cols, figsize=(n_cols*4, n_rows*3))
      sns.set(font_scale=1)
      axes = axes.flatten()
    
      for i, var in enumerate(varj):
      # POP
       subset = df_melted[df_melted['IQM'] == var]
       # below determines the tag on hovering cursor, 2st line shortened
       #subset["ID"] = subset["Bids_name"].str.extract(r'(\d{4})_ses')
       subset.loc[:,["ID"]] = subset.loc[:,["Bids_name"]]
       sns.violinplot(data=subset, x='Value', fill=True, ax=axes[i], color="skyblue")
       sns.boxplot(data=subset, x='Value', fill=True, linewidth=1.5, linecolor="red", medianprops={"color": "r", "linewidth": 2},boxprops={"facecolor": "pink","linewidth": 1.5},  ax=axes[i])
       sns.stripplot(data=subset, x='Value', linewidth=1.5, color="red", edgecolor="r",  ax=axes[i])
      
       try:
        print("Displaying Outlier stats") 
        subset.loc[:,["Value"]] = subset.loc[:,["Value"]].astype(float)
        q1 = subset["Value"].quantile(0.25)
        q3 = subset["Value"].quantile(0.75)
        iqr = q3 - q1

        # 3. Define outlier boundaries
        lower_bound = q1 - 1.5 * iqr # ~3std, Tukey
        upper_bound = q3 + 1.5 * iqr

        # 4. Identify outliers
        outliers = []
        outliers = subset[(subset["Value"]< lower_bound) | (subset["Value"] > upper_bound)]

        # 5. Quantify the percentage
        total_points = len(subset["Value"])
        num_outliers = len(outliers)
        percentage_outliers = (num_outliers / total_points) * 100

        print(f"Total Data Points in {var}: {total_points}")
        print(f"Number of Outliers in {var}: {num_outliers}")
        print(f"Percentage of Outliers in {var}: {percentage_outliers:.2f}%")
      
       # Apply the flag per category group
        sns.stripplot(data=outliers, x='Value', linewidth=1.5, color="yellow", edgecolor="y",  ax=axes[i])
       except ValueError:
        print("Insufficient data for estimates")
       
       # SINGLE
       subset2 = df_melted_SINGLE[df_melted_SINGLE['IQM'] == var]
       subset2.loc[:,["Value"]] = pd.to_numeric(subset2["Value"], errors='coerce')
       sns.stripplot(data=subset2, x='Value', linewidth=3.5, color="green", edgecolor="green",  ax=axes[i])
       var2=var.replace('_', '\\_')
       axes[i].set_title(f'$\\bf{{{var2}}}$ in {total_points} subs. & ({num_outliers}){percentage_outliers:.2f}% out.',fontsize=10)
       axes[i].tick_params(axis='x', labelsize=10)
       axes[i].tick_params(axis='y', labelsize=10)
       cursor = mplcursors.cursor(axes[i],hover=True)
       # after fixing iloc we have sel.index giving nan (?!)
       cursor.connect("add", lambda sel: sel.annotation.set_text(subset["ID"].iloc[int(sel.index)]))
       
       
      fig.suptitle(basename, fontsize=14)
      plt.rcParams['text.usetex'] = False
      plt.subplots_adjust(wspace=0.1, hspace=0.5)
      plt.draw()
      
      #args.output
      plt.savefig(rf"{args.output}/{args.subject}_{args.modality}_plot_iteration_{j}.pdf", bbox_inches='tight')
      plt.pause(1)
    plt.show()    

if __name__ == '__main__':
    main()


