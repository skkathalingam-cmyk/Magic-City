#pragma once

#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "MagicCityGameInstance.generated.h"

class UMagicCitySaveGame;

UCLASS()
class MAGIC_CITY_API UMagicCityGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	UMagicCityGameInstance();

	virtual void Init() override;

	UFUNCTION(BlueprintCallable, Category = "MagicCity|Narrative")
	void SetStoryFlag(FName FlagName, bool bValue);

	UFUNCTION(BlueprintPure, Category = "MagicCity|Narrative")
	bool GetStoryFlag(FName FlagName) const;

	UFUNCTION(BlueprintCallable, Category = "MagicCity|Narrative")
	void SetActiveProtagonist(FName ProtagonistId);

	UFUNCTION(BlueprintPure, Category = "MagicCity|Narrative")
	FName GetActiveProtagonist() const { return ActiveProtagonist; }

	UFUNCTION(BlueprintCallable, Category = "MagicCity|Save")
	bool SaveGameToSlot(const FString& SlotName = TEXT("MagicCity_Slot0"), int32 UserIndex = 0);

	UFUNCTION(BlueprintCallable, Category = "MagicCity|Save")
	bool LoadGameFromSlot(const FString& SlotName = TEXT("MagicCity_Slot0"), int32 UserIndex = 0);

protected:
	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Narrative")
	int32 CurrentChapter = 1;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Narrative")
	FName ActiveProtagonist = FName(TEXT("Marcus"));

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Narrative")
	TMap<FName, bool> StoryFlags;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Wanted")
	int32 MarcusSuspicionLevel = 0;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Wanted")
	int32 ValHeatLevel = 0;
};
